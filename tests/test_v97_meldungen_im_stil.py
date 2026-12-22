# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 420 (Nutzer 16.12.2026: „nicht unser Design!“): einfache Meldungen (showinfo, showwarning, showerror, askyesno) im Stil
# der Rückfragen statt im Windows-Fenster.
import os, sys, json, time
PAKET = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, PAKET)
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


import tkinter as tk
from tkinter import ttk, messagebox
import gui_dialoge as D
import gui_stil

print("1) Überschrift und Text")
for text, soll in (
        ("Gerade läuft ein Lauf oder eine Aufgabe – bitte warten, bis sie fertig ist.",
         ("Gerade läuft ein Lauf oder eine Aufgabe", "Bitte warten, bis sie fertig ist.")),
        ("Bitte zuerst Fotos markieren.", ("Bitte zuerst Fotos markieren", "")),
        ("Plan erstellt: 3 Dateien.\n\nEinzelheiten im Protokoll.", ("Plan erstellt", "3 Dateien.\n\nEinzelheiten im Protokoll.")),
        ("Alles löschen? Das lässt sich nicht rückgängig machen.", ("Alles löschen?", "Das lässt sich nicht rückgängig machen.")),
        ("Nicht möglich (z. B. Netzlaufwerk). Trotzdem weiter?", ("Nicht möglich (z. B. Netzlaufwerk)", "Trotzdem weiter?")),
        ("Fenster „A“ bzw. „B“ schließen. Dann weiter.", ("Fenster „A“ bzw. „B“ schließen", "Dann weiter.")),
        ("Konnte nicht speichern:\nC:\\Fotos - alt\\x.jpg", ("Konnte nicht speichern", "C:\\Fotos - alt\\x.jpg"))):
    check(text[:45].replace("\n", " "), D.meldung_teilen(text) == soll, D.meldung_teilen(text))
lang = "Wort " * 40
check("Zu langer erster Satz: keine Überschrift, Text ganz", D.meldung_teilen(lang) == (None, lang.strip()))
check("Satz läuft in der nächsten Zeile weiter: ganz lassen", D.meldung_teilen("Werte aus\nX\nnehmen?") == (None, "Werte aus\nX\nnehmen?"))
check("Pfad in der ersten Zeile wird nie zerteilt", D.meldung_teilen("C:\\Fotos - alt")[0] in (None, "C:\\Fotos - alt"))

print("2) Fenster")
root = tk.Tk()
root.geometry("900x600+50+50")
gui_stil.richte_neuen_stil_ein(root)
root.update()
vorher = {n: getattr(messagebox, n) for n in ("showinfo", "showwarning", "showerror", "askyesno")}


def texte(w):
    erg = []
    for c in w.winfo_children():
        if isinstance(c, (ttk.Label, tk.Label)):
            erg.append(str(c.cget("text")))
        erg += texte(c)
    return erg


def zeige(funktion, druecken, **k):
    gesehen = {}

    def handeln():
        d, knoepfe = D.LETZTER_DIALOG
        gesehen.update(texte=texte(d), knoepfe=[str(b.cget("text")) for b in knoepfe],
                       ampel=[c.ampel for r in d.winfo_children() for f in r.winfo_children() for c in f.winfo_children()
                              if hasattr(c, "ampel")])
        if druecken is None:
            d.event_generate("<Escape>")
            if d.winfo_exists():
                d.destroy()
        else:
            knoepfe[druecken].invoke()
    D.LETZTER_DIALOG = None
    root.after(150, handeln)
    gesehen["wert"] = funktion("Titel", k.pop("text"), **k)
    return gesehen


try:
    D.meldungen_im_stil()
    g = zeige(messagebox.showinfo, 0, text="Gerade läuft ein Lauf – bitte warten.")
    check("Hinweis: blaues „i“, Überschrift, Text, OK", g["ampel"] == ["info"] and g["texte"][:2] == ["Gerade läuft ein Lauf", "Bitte warten."]
          and g["knoepfe"] == ["OK"] and g["wert"] == "ok", g)
    g = zeige(messagebox.showerror, 0, text="Export fehlgeschlagen: Platte voll")
    check("Fehler: rot", g["ampel"] == ["rot"] and g["texte"][:2] == ["Export fehlgeschlagen", "Platte voll"], g)
    g = zeige(messagebox.showwarning, 0, text=lang)
    check("Warnung: gelb, allgemeine Überschrift bei langem Text", g["ampel"] == ["gelb"] and g["texte"][0] == "Achtung", g)
    g = zeige(messagebox.askyesno, 0, text="Verwerfen?")
    check("Frage: Ja", g["wert"] is True and g["knoepfe"] == ["Ja", "Nein"] and g["ampel"] == ["frage"], g)
    check("Frage: Nein", zeige(messagebox.askyesno, 1, text="Verwerfen?")["wert"] is False)
    check("Frage: Esc/Schließen gilt als Nein", zeige(messagebox.askyesno, None, text="Verwerfen?", icon="warning")["wert"] is False)
    g = zeige(lambda t, x: D.rueckfrage(root, "Kopf", [("text", "Inhalt")], "Löschen"), 0, text="")
    check("Gegliederte Rückfragen behalten ihre eigenen Knöpfe", g["wert"] is True and g["knoepfe"][0] == "Löschen", g)
finally:
    for n, f in vorher.items():
        setattr(messagebox, n, f)
    D._ASKYESNO = vorher["askyesno"]

print("Schritt 440: Blau nur für Info, Gelb wenn etwas nicht ausgeführt wurde")
import glob, re
BLAU = {"fertig", "keine", "geloescht", "angelegt", "fehlt", "kein_bericht", "kein_vergleich", "keine_liste", "gewechselt",
        "nichts_nachzuarbeiten", "plan_erstellt", "nichts_umzubenennen", "kein_rueckgaengig", "nichts_zurueck", "keine_berichte", "leer",
        "keine_protokolle_ordner", "keine_protokolle", "nichts_geaendert",
        "fertig_papierkorb",      # erledigt, oder es ist nichts zu tun (Schritt 479: Duplikate im Papierkorb)
        "keine_mehr"}             # Schritt 501: „Duplikate ansehen“ - die doppelten Dateien sind schon weg
falsch = []
for pfad in glob.glob(os.path.join(PAKET, "gui_*.py")):
    quelle = open(pfad, encoding="utf-8").read()
    for m in re.finditer(r'messagebox\.showinfo\(gui_einstellungen\.TITEL,\s*_\w+\(((?:\s*"?\w+"?,?)+)', quelle):
        schluessel = re.findall(r'"(\w+)"', m.group(1))
        if schluessel and schluessel[-1] not in BLAU:
            falsch.append((os.path.basename(pfad), schluessel))
check("blaue Meldungen: nur erledigt oder nichts zu tun (neue bewusst eintragen, sonst showwarning)", not falsch, falsch)

print("3) Anschluss und Sprachen")
start = open(os.path.join(PAKET, "Fotiqueta.py"), encoding="utf-8").read()
check("Programmstart schaltet um", "gui_dialoge.meldungen_im_stil()" in start)
for s in ("de", "en", "es"):
    a = json.load(open(os.path.join(PAKET, "sprachen", s, "allgemein.json"), encoding="utf-8"))
    check(f"{s}: Ja/Nein und allgemeine Überschriften", a["ja"] and a["nein"] and set(a["meldung"]) == {"info", "frage", "warnung", "fehler"})
root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
