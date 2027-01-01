# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 250 (Nutzer 01.12.2026): (1) Häkchen „Sprache der Tags folgt der Programmsprache“ (TAG_SPRACHE_FOLGT) unter
# „Technik & System › Programm“ - neu beginnende Nutzer haben es gesetzt, bestehende Einstellungen nicht; die Tag-Sprache
# wechselt mit der Programmsprache beim Neustart. (2) Auswahl „Sprache der Tags“ rechts in der Reiterzeile von „Fotos
# taggen“ (vorher versteckt unter „KI & Kontext“), Zeile in Start-Rückfrage und Lauf-Kopf.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
IN = sys.modules["ft_inhalt"]
SP = sys.modules["ft_sprache"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


tmp = tempfile.mkdtemp()
ft.TAG_SPRACHE = "de"

print("1) Laden des Kerns: Tag-Sprache folgt der Programmsprache")
pf = os.path.join(tmp, "e.json")
SP.SPRACHE = "en"
json.dump({"SPRACHE": "en", "TAG_SPRACHE": "de", "TAG_SPRACHE_FOLGT": True}, open(pf, "w", encoding="utf-8"))
check("Häkchen gesetzt: gespeicherte Tag-Sprache wird durch die Programmsprache ersetzt",
      IN.waehle_aus_einstellungen(pf) == "en" and ft.TAG_SPRACHE == "en")
ft.TAG_SPRACHE = "de"
json.dump({"SPRACHE": "en", "TAG_SPRACHE": "es"}, open(pf, "w", encoding="utf-8"))
check("Ohne Häkchen (bestehende Einstellungen): eigene Tag-Sprache bleibt", IN.waehle_aus_einstellungen(pf) == "es")
json.dump({"SPRACHE": "en", "TAG_SPRACHE": "es", "TAG_SPRACHE_FOLGT": False}, open(pf, "w", encoding="utf-8"))
check("Häkchen aus: eigene Tag-Sprache bleibt", IN.waehle_aus_einstellungen(pf) == "es")
SP.SPRACHE = "xx"                                  # Programmsprache ohne Tag-Sprache (z. B. künftige vierte Sprache)
json.dump({"TAG_SPRACHE": "es", "TAG_SPRACHE_FOLGT": True}, open(pf, "w", encoding="utf-8"))
check("Programmsprache ohne passende Tag-Sprache: gespeicherte bleibt", IN.waehle_aus_einstellungen(pf) == "es")
SP.SPRACHE = "de"; SP.neu_laden()
ft.TAG_SPRACHE = "de"

print("2) Erster Start: Häkchen gesetzt")
neu = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
check("erststart schreibt TAG_SPRACHE_FOLGT = True", SP.erststart(neu, frage=lambda v: "es") == "es"
      and json.load(open(neu, encoding="utf-8")).get("TAG_SPRACHE_FOLGT") is True)

print("3) Einstellungen der Oberfläche")
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
GE = gui.gui_einstellungen
SP = sys.modules["ft_sprache"]
check("Feld mit Beschriftung aus der Sprachdatei, nur Oberfläche, Vorgabe AUS",
      GE.BESCHRIFTUNG.get("TAG_SPRACHE_FOLGT") == SP.text("einstellungen", "felder", "TAG_SPRACHE_FOLGT", "text")
      and "TAG_SPRACHE_FOLGT" in GE.NUR_GUI and GE.STANDARD["TAG_SPRACHE_FOLGT"] is False)
check("Eigene Wahl: nie durch eine neue Programm-Vorgabe ersetzt", "TAG_SPRACHE_FOLGT" not in GE.gespeicherte_vorgaben())
SP.SPRACHE = "es"
check("Laden mit Häkchen: Tag-Sprache = Programmsprache",
      GE.lade_einstellungen(neu)["TAG_SPRACHE"] == "es")
pf2 = os.path.join(tmp, "alt.json")
json.dump({"SPRACHE": "es", "TAG_SPRACHE": "de"}, open(pf2, "w", encoding="utf-8"))
w = GE.lade_einstellungen(pf2)
check("Laden bestehender Einstellungen (ohne Schlüssel): Häkchen aus, Tag-Sprache bleibt",
      w["TAG_SPRACHE_FOLGT"] is False and w["TAG_SPRACHE"] == "de")
w = dict(GE.STANDARD, BILD_ORDNER=tmp, TAG_SPRACHE="de", TAG_SPRACHE_FOLGT=True)
check("Übernehmen mit Häkchen: der Lauf nimmt die Programmsprache", GE.uebernehme_einstellungen(w) == []
      and ft.TAG_SPRACHE == "es", ft.TAG_SPRACHE)
w["TAG_SPRACHE_FOLGT"] = False
check("Übernehmen ohne Häkchen: gewählte Tag-Sprache", GE.uebernehme_einstellungen(w) == [] and ft.TAG_SPRACHE == "de")
SP.SPRACHE = "de"
ft.TAG_SPRACHE = "de"

print("4) Texte")
for k in ("de", "en", "es"):
    check(f"{k}: alle neuen Texte vorhanden", all(isinstance(x, str) and x for x in (
        SP.eintrag("einstellungen", "felder", "TAG_SPRACHE_FOLGT", "hinweis", sprache=k),
        SP.eintrag("haupt", "sprache", "neustart_tags", sprache=k),
        SP.eintrag("texte", "start", "sprache", sprache=k),           # Schritt 284
        SP.eintrag("kern", "start", "tag_sprache", sprache=k),
        SP.eintrag("seite_einstellungen", "tag_sprache", "folgt", sprache=k),
        SP.eintrag("seite_einstellungen", "tag_sprache", "folgt_hinweis", sprache=k))))
    check(f"{k}: Hinweis zu „Sprache“ sagt nicht mehr „Tags bleiben Deutsch“",
          "Deutsch (Inhaltssprache)" not in SP.eintrag("einstellungen", "felder", "SPRACHE", "hinweis", sprache=k)
          and "German (content" not in SP.eintrag("einstellungen", "felder", "SPRACHE", "hinweis", sprache=k)
          and "alemán (idioma" not in SP.eintrag("einstellungen", "felder", "SPRACHE", "hinweis", sprache=k))
kern_src = open(os.path.join(paket, "Fotiqueta_kern.py"), encoding="utf-8").read()
check("Lauf-Kopf nennt die Sprache der Tags (jeder Modus)", '_kt_text("start", "tag_sprache"' in kern_src)
haupt_src = open(os.path.join(paket, "gui_texte.py"), encoding="utf-8").read()     # Schritt 284: Start-Rückfrage aus gui_texte
check("Start-Rückfrage nennt die Sprache der Tags", '_tx_text("start", "sprache"' in haupt_src)

try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

print("5) Oberfläche")
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(a[1] if len(a) > 1 else "")
gui.messagebox.showwarning = gui.messagebox.showinfo
alt_bib = ft.BIBLIOTHEK_ORDNER
ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
try:
    pfw = os.path.join(tempfile.mkdtemp(), "gui.json")
    json.dump({"SPRACHE": "de", "TAG_SPRACHE": "en"}, open(pfw, "w", encoding="utf-8"))
    fenster = tk.Toplevel(root); fenster.withdraw()
    fenster.attributes("-alpha", 0.0)
    app = gui.App(fenster, pfw)
    leiste = app.unter_tabs["ki"].master
    check("Auswahl rechts in der Reiterzeile, nicht mehr unter „KI & Kontext“",
          app.tag_sprache_box.master.master is leiste and app.tag_sprache_leiste.pack_info()["side"] == "right")
    check("Wert fett dunkelblau (eigener Stil)", app.tag_sprache_box.cget("style") == "Wert.TCombobox"
          and "bold" in str(app.tag_sprache_box.cget("font")))
    check("Bestehende Einstellung: Häkchen aus, Auswahl frei, English gewählt",
          not app.vars["TAG_SPRACHE_FOLGT"].get() and str(app.tag_sprache_box.cget("state")) == "readonly"
          and app.tag_sprache_box.get() == "English" and not app.tag_sprache_folgt_info.winfo_manager())
    # Schritt 296, Nachtrag 3 (Nutzer 08.12.2026): Häkchen bei der Sprachauswahl - seit Schritt 495 in der Karte
    # „Sprache“ in einer eigenen Zeile unter der Auswahl (die Karte ist nur noch halb so breit)
    check("Häkchen steht unter „Technik & System › Sprache“ direkt unter der Sprachauswahl",
          app.tag_sprache_folgt_haken.master is app.sprache_box.master.master
          and app.tag_sprache_folgt_haken.master is app.programm_gruppen["sprache"].inhalt
          and app.tag_sprache_folgt_haken.pack_info()["side"] == "top")
    # Schritt 581 (Nutzer 31.12.2026): unter dem Häkchen steht, wo man die Sprache der Tags wählt
    weg = app.tag_sprache_weg
    check("Schritt 581: ohne Häkchen nennt die Zeile darunter die geltende Tag-Sprache", "English" in weg.cget("text") and "Fotos taggen" in weg.cget("text")
          and str(weg.cget("cursor")) == "hand2", weg.cget("text"))
    app.zeige_seite("system"); app._zur_tag_sprache()
    check("… ein Klick führt zu „Fotos taggen“", app.aktive_seite == "taggen")
    meldungen.clear()
    app.vars["TAG_SPRACHE_FOLGT"].set(True); app.tag_sprache_folgt_geaendert()
    app.zeige_seite("system"); app._zur_tag_sprache()
    check("… mit Häkchen steht da, wie man es trennt, ohne Klick", "Häkchen wegnehmen" in weg.cget("text") and app.aktive_seite == "system"
          and str(weg.cget("cursor")) == "", weg.cget("text"))
    gespeichert = json.load(open(pfw, encoding="utf-8"))
    check("Häkchen setzen: Tag-Sprache sofort = Programmsprache (Deutsch), gespeichert, Hinweis",
          ft.TAG_SPRACHE == "de" and app.vars["TAG_SPRACHE"].get() == "de" and gespeichert.get("TAG_SPRACHE_FOLGT") is True
          and gespeichert.get("TAG_SPRACHE") == "de" and meldungen and "Deutsch" in meldungen[-1], (gespeichert, meldungen))
    check("Auswahl gesperrt, Zusatz „folgt der Programmsprache“ sichtbar",
          str(app.tag_sprache_box.cget("state")) == "disabled" and app.tag_sprache_folgt_info.winfo_manager() == "pack")
    app.zeige_seite("taggen")
    app._tag_sprache_gesperrt_klick()
    check("Klick auf die gesperrte Auswahl führt zu „Technik & System“", app.aktive_seite == "system"
          if hasattr(app, "aktive_seite") else True)
    app.setze_modus("analyse"); app.setze_modus("normal")
    check("Moduswechsel hebt die Sperre nicht auf", str(app.tag_sprache_box.cget("state")) == "disabled")
    # Programmsprache wechseln: Hinweis nennt, dass die Tags mitwechseln
    meldungen.clear()
    app.sprache_box.set("English"); app.sprache_gewaehlt()
    check("Programmsprache wechseln: Hinweis (neue Sprache) sagt, dass auch die Tags wechseln",
          meldungen and meldungen[-1].startswith(SP.eintrag("haupt", "sprache", "neustart_tags", sprache="en").split("{")[0])
          and "Fotiqueta" in meldungen[-1] and "{" not in meldungen[-1]
          and SP.eintrag("haupt", "sprache", "neustart_tags", sprache="en").split("}")[1][:30] in meldungen[-1],
          meldungen)
    check("Bis zum Neustart bleibt die Tag-Sprache", ft.TAG_SPRACHE == "de")
    check("Nach dem Neustart: Tag-Sprache folgt (Kern liest die Einstellungen)",
          (setattr(SP, "SPRACHE", "en") or IN.waehle_aus_einstellungen(pfw)) == "en")
    SP.SPRACHE = "de"; ft.TAG_SPRACHE = "de"
    app.vars["TAG_SPRACHE_FOLGT"].set(False); app.tag_sprache_folgt_geaendert()
    check("… und die Zeile nennt wieder die Sprache", "Deutsch" in app.tag_sprache_weg.cget("text"), app.tag_sprache_weg.cget("text"))
    app.vars["TAG_SPRACHE"].set("es")
    check("… auch nach einem Wechsel auf „Fotos taggen“", "Español" in app.tag_sprache_weg.cget("text"), app.tag_sprache_weg.cget("text"))
    app.vars["TAG_SPRACHE"].set("de")
    check("Häkchen entfernen: Auswahl wieder frei, Tag-Sprache bleibt",
          str(app.tag_sprache_box.cget("state")) == "readonly" and app.vars["TAG_SPRACHE"].get() == "de"
          and json.load(open(pfw, encoding="utf-8")).get("TAG_SPRACHE_FOLGT") is False)
    fenster.destroy()

    # Breite: in jeder Sprache passt die Reiterzeile samt Auswahl und Zusatz in die Startgröße
    for k in ("de", "en", "es"):
        SP.SPRACHE = k; SP.neu_laden()
        g = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(g)
        g.lade_modelle = lambda url: []
        g.messagebox.showinfo = lambda *a, **kw: None
        g.messagebox.showwarning = g.messagebox.showinfo
        pfk = os.path.join(tempfile.mkdtemp(), "gui.json")
        json.dump({"SPRACHE": k, "TAG_SPRACHE_FOLGT": True}, open(pfk, "w", encoding="utf-8"))
        f2 = tk.Toplevel(root); f2.withdraw(); f2.attributes("-alpha", 0.0)
        a2 = g.App(f2, pfk)
        a2.root.geometry("1324x1400+-4000+0"); a2.root.deiconify(); a2.root.update()
        a2.root.withdraw(); a2.root.update()
        a2.passe_fenstergroesse(a2.root)
        g0 = g.lies_geometrie(a2.root.geometry())
        a2.root.geometry(f"{g0[0]}x{g0[1]}+-4000+0"); a2.root.deiconify(); a2.zeige_seite("taggen"); a2.root.update()
        rechts = a2.tag_sprache_folgt_info.winfo_rootx() + a2.tag_sprache_folgt_info.winfo_width()
        tabs_rechts = max(t.winfo_rootx() + t.winfo_width() for t in a2.unter_tabs.values())
        check(f"{k}: Reiterzeile mit Auswahl + Zusatz passt in die Startgröße, überdeckt keinen Reiter",
              a2.tag_sprache_folgt_info.winfo_ismapped() and rechts <= a2.root.winfo_rootx() + a2.root.winfo_width()
              and tabs_rechts <= a2.tag_sprache_leiste.winfo_rootx(), (g0, rechts, tabs_rechts))
        check(f"{k}: folgt -> Tag-Sprache = Programmsprache", a2.vars["TAG_SPRACHE"].get() == k)
        a2.root.withdraw(); f2.destroy()
finally:
    SP.SPRACHE = "de"; SP.neu_laden()
    ft.BIBLIOTHEK_ORDNER = alt_bib
    ft.TAG_SPRACHE = "de"
    ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
