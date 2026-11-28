# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 137: Fehlerbehebungen nach externen Code-Analysen - nur EIN Programmfenster je PC (eigene Programm-Sperre,
# zweiter Start holt das offene Fenster nach vorne und beendet sich).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, importlib.util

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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


try:
    import tkinter  # noqa: F401
    import Fotiqueta as gui
except Exception as e:
    gui = None
    print(f"  (Oberfläche nicht ladbar: {e} - Teil übersprungen)")

print("1) Programm-Sperre: nur ein Fenster je PC")
check("Eigene Sperrdatei (nicht dieselbe wie die Lauf-Sperre)",
      os.path.normcase(ft.PROGRAMM_SPERR_DATEI) != os.path.normcase(ft.SPERR_DATEI), ft.PROGRAMM_SPERR_DATEI)
if gui:
    d = tempfile.mkdtemp()
    pfad = os.path.join(d, "Programm.lock")
    alt = gui.PROGRAMM_SPERRE
    try:
        check("Erster Start: Sperre gehalten", gui.programm_sperre_erwerben(pfad) == "ok")
        erste = gui.PROGRAMM_SPERRE
        check("Zweiter Start: 'läuft bereits'", gui.programm_sperre_erwerben(pfad) == "laeuft")
        check("Sperre des ersten Fensters bleibt gehalten", gui.PROGRAMM_SPERRE is erste and erste.datei is not None)
        lauf = ft.LaufSperre(os.path.join(d, "Lauf.lock"))
        try:
            lauf.erwerben()
            check("Lauf-Sperre im selben Programm weiter möglich", lauf.datei is not None)
        except Exception as e:
            check("Lauf-Sperre im selben Programm weiter möglich", False, e)
        finally:
            lauf.freigeben()
        erste.freigeben()
        check("Nach dem Beenden: neuer Start wieder möglich", gui.programm_sperre_erwerben(pfad) == "ok")
        gui.PROGRAMM_SPERRE.freigeben()
        check("Sperrdatei nicht anlegbar: Programm startet trotzdem ('unmoeglich')",
              gui.programm_sperre_erwerben(os.path.join(d, "fehlt", "x", "Programm.lock")) == "unmoeglich")
    finally:
        gui.PROGRAMM_SPERRE = alt

    print("2) Zweiter Start zeigt Hinweis und öffnet kein zweites Fenster")
    from tkinter import messagebox
    gesehen, gebaut = [], []
    _alt = (gui.programm_sperre_erwerben, gui.vorhandenes_fenster_zeigen, gui.hinweis_im_vordergrund, gui.App)
    try:
        gui.programm_sperre_erwerben = lambda pfad=None: "laeuft"
        gui.vorhandenes_fenster_zeigen = lambda: True
        gui.hinweis_im_vordergrund = lambda titel, text: gesehen.append(text)    # Schritt 147: immer im Vordergrund
        gui.App = lambda *a, **k: gebaut.append(1)
        try:
            gui.starte_gui()
            check("Kein zweites Hauptfenster", not gebaut, gebaut)
            check("Hinweis „bereits geöffnet“ + nach vorne geholt",
                  len(gesehen) == 1 and "bereits geöffnet" in gesehen[0] and "nach vorne" in gesehen[0], gesehen)
        except Exception as e:
            check("Zweiter Start ohne Fehler", False, e)
        gesehen.clear()
        gui.vorhandenes_fenster_zeigen = lambda: False
        try:
            gui.starte_gui()
            check("Fenster nicht gefunden: Hinweis auf die Taskleiste", gesehen and "Taskleiste" in gesehen[0], gesehen)
        except Exception as e:
            check("Zweiter Start ohne Fehler (Fenster nicht gefunden)", False, e)
    finally:
        gui.programm_sperre_erwerben, gui.vorhandenes_fenster_zeigen, gui.hinweis_im_vordergrund, gui.App = _alt
    import inspect
    _q = inspect.getsource(gui.hinweis_im_vordergrund)
    check("Schritt 147: Hinweis des zweiten Starts mit MB_TOPMOST (immer im Vordergrund)",
          "0x40000" in _q and "MessageBoxW" in _q)

print("3) Gesichter-Sicherung liest das KI-Protokoll samt offenem Journal")
import json
import ft_gesichter
import ft_protokoll
d3 = tempfile.mkdtemp()
foto = os.path.join(d3, "a.jpg")
open(foto, "wb").close()
prot = os.path.join(d3, ft.KI_PROTOKOLL_DATEI)
json.dump({"a.jpg": {"subject": ["alt"], "status": "done"}}, open(prot, "w", encoding="utf-8"))
ft_protokoll.merke_ki_eintrag({"protokoll_pfad": prot, "protokoll": {}}, "a.jpg", {"subject": [], "editor": "x"})
p, schl, eintrag = ft_gesichter._protokoll_fuer(foto)
check("Eintrag aus dem Journal (nicht der veraltete aus der JSON)",
      p == prot and schl == "a.jpg" and eintrag == {"subject": [], "editor": "x"}, (p, schl, eintrag))
os.remove(prot)
p, schl, eintrag = ft_gesichter._protokoll_fuer(foto)
check("Nur Journal (JSON fehlt): Protokoll trotzdem gefunden", p == prot and eintrag and eintrag.get("editor") == "x",
      (p, eintrag))

if gui:
    print("4) Tag-Editor prüft beim Schreiben nur, was er braucht")
    werte = dict(gui.STANDARD)
    werte["BILD_ORDNER"] = os.path.join(d3, "gibt_es_nicht")
    werte["EXIFTOOL_ORDNER"] = ""
    alt_ordner = ft.BILD_ORDNER
    check("Ohne Einschränkung: ungültiger Bilderordner ist ein Fehler",
          any("Bilderordner" in f for f in gui.uebernehme_einstellungen(werte)))
    fehler = gui.uebernehme_einstellungen(werte, pruefe=gui.TAGEDITOR_PRUEFT)
    check("Tag-Editor: ungültiger Bilderordner blockiert nicht", fehler == [], fehler)
    check("… und der Bilderordner bleibt unverändert", ft.BILD_ORDNER == alt_ordner, ft.BILD_ORDNER)
    werte["EXIFTOOL_ORDNER"] = os.path.join(d3, "kein_exiftool")
    check("Tag-Editor: ungültiger ExifTool-Ordner bleibt ein Fehler",
          any("ExifTool" in f for f in gui.uebernehme_einstellungen(werte, pruefe=gui.TAGEDITOR_PRUEFT)))

print("5) Feste Dateinamen stimmen überein")
import dateinamen_bereinigen as db
check("Problemfotos-Datei: dateinamen_bereinigen = ft_einstellungen", db.PROBLEMFOTOS == ft.PROBLEMFOTOS_DATEI,
      (db.PROBLEMFOTOS, ft.PROBLEMFOTOS_DATEI))
bat = open(os.path.join(paket, "EXE_erstellen.bat"), encoding="cp1252", errors="replace").read()
fehlend = [n[3:-3] for n in os.listdir(paket) if n.startswith("ft_") and n.endswith(".py")
           and n[3:-3] not in bat.split("for %%m in (")[1].split(")")[0].split()]
check("EXE_erstellen.bat prüft alle ft_-Module vorab", not fehlend, fehlend)

print("6) Schritt 145: Rückfrage am Laufende sperrt nicht aus, wenn das Fenster minimiert ist")
if gui:
    import tkinter as tk
    try:
        root = tk.Tk()
        root.geometry("300x200+100+100")
        root.update()
        root.iconify()
        root.update()
        dlg = tk.Toplevel(root)
        dlg.transient(root)
        tk.Label(dlg, text="Test").pack()
        root.update()
        gui.dialog_vorne_halten(dlg, root, takt=50)
        root.update()
        check("Minimiert: Rückfrage unsichtbar -> keine Sperre (Taskleiste kann wiederherstellen)",
              root.grab_current() is None, root.grab_current())
        root.deiconify()
        root.update()
        for _ in range(20):                              # Prüftakt laufen lassen
            root.after(60)
            root.update()
        check("Wiederhergestellt: Rückfrage sichtbar", bool(dlg.winfo_viewable()))
        check("… und sperrt jetzt das Hauptfenster", root.grab_current() is dlg, root.grab_current())
        dlg.destroy()
        root.update()
        check("Nach dem Schließen keine Sperre mehr", root.grab_current() is None)
        check("Taskleiste blinken: ohne Fenster-Handle kein Absturz", gui.taskleiste_blinken(root) in (True, False))
        root.destroy()
    except tk.TclError as e:
        print(f"  (keine Anzeige: {e} - Teil übersprungen)")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
