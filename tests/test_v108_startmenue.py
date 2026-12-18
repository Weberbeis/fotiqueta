# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 450 (Nutzer 17.12.2026: „Startmenü-Eintrag müssen wir auch noch realisieren“): Startmenü neben der Desktop-Verknüpfung.
# Arbeitet nur in Testordnern - nie im echten Startmenü oder auf dem echten Desktop.
import os, sys, gc, tempfile, importlib.util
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
M = sys.modules
V = M["ft_verknuepfung"]
tmp = tempfile.mkdtemp()
echt_start = V.startmenue_ordner
if os.name == "nt":
    s = echt_start()
    check("Startmenü › Programme des Benutzers wird gefunden", bool(s) and os.path.isdir(s), s)
    a = V.lege_an(sys.executable, os.path.join(tmp, "probe.lnk"))
    check("Verknüpfung anlegen und wieder lesen", V.gleicher_pfad(V.ziel_von(a), sys.executable), V.ziel_von(a))
else:
    check("ohne Windows: kein Startmenü, kein Absturz", echt_start() is None and V.verknuepfung_pfad(ort="startmenue") is None)

orte = {o: os.path.join(tmp, o) for o in ("desktop", "startmenue")}
for p in orte.values():
    os.makedirs(p)
V.desktop_ordner = lambda: orte["desktop"]
V.startmenue_ordner = lambda: orte["startmenue"]
# Attrappe: die „Verknüpfung“ ist eine Textdatei mit dem Ziel (läuft so auch ohne Windows)


def lege_an(ziel, lnk, **k):
    with open(lnk, "w", encoding="utf-8") as f:
        f.write(ziel)
    return lnk


def ziel_von(lnk):
    if not lnk or not os.path.isfile(lnk):
        return None
    with open(lnk, encoding="utf-8") as f:
        return f.read()


V.lege_an, V.ziel_von = lege_an, ziel_von
exe, alt = os.path.join(tmp, "Neu", "Fotiqueta.exe"), os.path.join(tmp, "Alt", "Fotiqueta.exe")
lnk = {o: os.path.join(p, V.NAME) for o, p in orte.items()}

print("1) Wonach beim Start gefragt wird")
check("nichts da: beide Orte, Startmenü zuerst", V.verknuepfungen_offen(exe, {}) == (["startmenue", "desktop"], []))
check("Desktop schon gefragt (bisherige Nutzer): nur noch Startmenü", V.verknuepfungen_offen(exe, {"gefragt": True}) == (["startmenue"], []))
check("beides gefragt: Ruhe", V.verknuepfungen_offen(exe, {"gefragt": True, "startmenue_gefragt": True}) == ([], []))
lege_an(alt, lnk["startmenue"])
check("Startmenü zeigt auf alten Ort: umstellen", V.verknuepfungen_offen(exe, {"gefragt": True}) == ([], [("startmenue", alt)]))
check("für diese EXE abgelehnt: Ruhe", V.verknuepfungen_offen(exe, {"gefragt": True, "startmenue_nicht_umstellen": exe}) == ([], []))
os.remove(lnk["startmenue"])

print("2) Hauptfenster")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as ex:
    print(f"ÜBERSPRUNGEN: ohne Fenster ({ex})")
    sys.exit(1 if fail else 0)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); sys.modules["gui"] = gui; gspec.loader.exec_module(gui)
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda t="", x="", **k: meldungen.append(x))
meldungen, fragen, wahl, umstellen = [], [], [0], [True]
gui.messagebox.askyesno = lambda t="", x="", **k: (meldungen.append(x), umstellen[0])[1]
app = gui.App(root, einstellungs_pfad=os.path.join(tmp, "e.json"))
gui.waehle_knopf = lambda eltern, text, optionen, **k: (fragen.append((k["kopf"], [o[0] for o in optionen])), optionen[wahl[0]][1])[1]
gui.programm_exe = lambda: exe


def start(wahl_nr=0, **merker):
    fragen.clear(); meldungen.clear(); wahl[0] = wahl_nr
    if os.path.exists(app.verknuepfung_merker()):
        os.remove(app.verknuepfung_merker())
    V.schreibe_merker(app.verknuepfung_merker(), bereinigen_gefragt=True, **merker)
    for p in lnk.values():
        if os.path.exists(p) and not merker.get("_bleibt"):
            os.remove(p)
    app.verknuepfung_beim_start()
    return [o for o in lnk if os.path.exists(lnk[o])]


da = start(0)
check("„Beides anlegen“ legt beide an, mit EINER Rückfrage", da == ["desktop", "startmenue"] and len(fragen) == 1 and len(fragen[0][1]) == 4,
      (da, fragen))
app.verknuepfung_beim_start()
check("danach keine Frage mehr", len(fragen) == 1, fragen)
check("„Nur Startmenü“", start(1) == ["startmenue"])
check("„Nur Desktop“", start(2) == ["desktop"])
da = start(-1); app.verknuepfung_beim_start()
check("„Nicht anlegen“: nichts angelegt, nicht wieder gefragt", da == [] and len(fragen) == 1, (da, fragen))
da = start(0, gefragt=True)
check("bisherige Nutzer: nur Frage zum Startmenü", da == ["startmenue"] and len(fragen[0][1]) == 2 and "Desktop" not in fragen[0][0], (da, fragen))
for p in lnk.values():
    lege_an(alt, p)
start(0, gefragt=True, startmenue_gefragt=True, _bleibt=True)
check("neue Version im neuen Ordner: beide mit einer Rückfrage umgestellt", len(meldungen) == 1 and not fragen
      and all(ziel_von(p) == exe for p in lnk.values()), (meldungen, fragen))

print("3) Ein Knopf zum Anlegen und Entfernen (Schritt 451)")
knopf = {o: app.programm_knoepfe["verknuepfung_" + o] for o in lnk}
NAMEN = {"startmenue": "Startmenü-Eintrag", "desktop": "Desktop-Verknüpfung"}
meldungen.clear()
for o, p in lnk.items():
    k = knopf[o]
    check(f"{o}: vorhanden -> „entfernen“", k.cget("text") == NAMEN[o] + " entfernen", k.cget("text"))
    app.verknuepfung_knopf(o)
    check(f"{o}: entfernt, Knopf zeigt wieder „anlegen“", not os.path.exists(p) and k.cget("text") == NAMEN[o] + " anlegen", k.cget("text"))
    app.verknuepfung_knopf(o)
    check(f"{o}: wieder angelegt, Knopf zeigt „entfernen“", ziel_von(p) == exe and k.cget("text").endswith("entfernen"), k.cget("text"))
check("ohne zusätzliche Meldungsfenster", not meldungen, meldungen)
os.remove(lnk["desktop"])
app.verknuepfung_knopf("desktop")
check("inzwischen im Explorer gelöscht: kein Fehler, Knopf stimmt wieder", not meldungen and knopf["desktop"].cget("text").endswith("anlegen"))
lege_an(alt, lnk["desktop"]); app.verknuepfung_knoepfe_zeigen()
check("zeigt auf eine andere EXE: „anlegen“ stellt um, löscht nichts", knopf["desktop"].cget("text").endswith("anlegen")
      and app.verknuepfung_knopf("desktop") and ziel_von(lnk["desktop"]) == exe)
app.verknuepfung_entfernen(ort="desktop"); fragen.clear(); app.verknuepfung_beim_start()
check("selbst entfernt: beim nächsten Start keine Frage", not fragen, fragen)
gui.programm_exe = lambda: None
fragen.clear(); app.verknuepfung_beim_start()
check("Start aus Python: keine Frage, Knopf gibt nur einen Hinweis", not fragen and app.verknuepfung_anlegen(ort="startmenue") is None
      and meldungen[-1:] and "Fotiqueta.exe" in meldungen[-1], (fragen, meldungen))
app.root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
