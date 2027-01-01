# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 502 (Nutzer 19.12.2026: „Die beiden Programme sollten sich Foto-Archive gegenseitig zuspielen können. Natürlich
# nur lokal“ - „Fotiqueta darf nie die Zugangsdaten von einem Cloud-Sync oder anderen Diensten erhalten. NUR Fotiqueta
# Albums ist die Schnittstelle zu anderen Diensten“): Übergabe zwischen Fotiqueta und Fotiqueta Albums (uebergabe.py),
# Knopf „Mit Cloud abgleichen …“ im Fenster „Alben“, Empfang im Hauptfenster, gemeinsame Schreibsperre.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, ast, json, glob, time, shutil, tempfile, threading, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
tmp = tempfile.mkdtemp(prefix="Fotiqueta_Uebergabe_")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")          # Eingänge beider Programme nur hier
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
import uebergabe as UG
import ft_exiftool as FX
import ft_einstellungen as E
import ft_ausgabe
import foto_backups as FB
import gui_alben as GA
import gui_haupt as GH
import gui_dialoge as GD

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


# Was Fotiqueta nie bekommen darf: Zugangsdaten und Angaben einer Verbindung von Fotiqueta Albums
GEHEIM = ("cloud.example.org", "erika", "app-passwort-123", "Zuhause", "Takeout")
DIENST_MODULE = {"verbindungen", "tresor", "nc_schnittstelle", "dienste", "dienst_basis", "takeout", "uebertragung",
                 "album_tags", "keyring"}

print("1) Grenze: Fotiqueta kennt keine Dienste und keine Zugangsdaten")
quellen = [p for p in glob.glob(os.path.join(paket, "*.py")) if "Tests" not in os.path.basename(p)]   # Programm, nicht die Tests
gefunden = []
for p in quellen:
    with open(p, encoding="utf-8") as f:
        baum = ast.parse(f.read())
    for n in ast.walk(baum):
        namen = [a.name for a in n.names] if isinstance(n, ast.Import) else \
            [n.module or ""] if isinstance(n, ast.ImportFrom) else []
        gefunden += [(os.path.basename(p), x) for x in namen if x.split(".")[0] in DIENST_MODULE]
check("kein Modul von Fotiqueta bindet Dienst-/Tresor-Module von Fotiqueta Albums ein", not gefunden, gefunden)
erwaehnt = []
for p in quellen:
    with open(p, encoding="utf-8") as f:
        if "Nextcloud-Alben" in f.read():
            erwaehnt.append(os.path.basename(p))
check("Einstellungsordner von Fotiqueta Albums nur in uebergabe.py (Eingang) und bei den Sicherungsläufen",
      set(erwaehnt) <= {"uebergabe.py", "ft_sicherung.py", "foto_backups.py"}, erwaehnt)
check("Übergabe trägt nur Ordner, Ziel, Album (+ Version, Absender, Zeit)",
      set(UG.FELDER) == {"version", "von", "ordner", "ziel", "album", "zeit"}, UG.FELDER)
_d = UG.bauen("albums", "fotiqueta", tmp, "editor")
for feld in ("server", "benutzer", "passwort", "token", "export", "verbindung"):
    try:
        UG.pruefen(dict(_d, **{feld: "x"}), "fotiqueta")
        check(f"Feld „{feld}“ wird beim Empfang abgelehnt", False)
    except UG.UebergabeFehler:
        check(f"Feld „{feld}“ wird beim Empfang abgelehnt", True)
check("Fotiqueta nimmt nur das Ziel „editor“ an", UG.PROGRAMME["fotiqueta"]["ziele"] == ("editor",))
with open(os.path.join(paket, "EXE_erstellen.bat"), encoding="utf-8") as f:
    check("EXE_erstellen.bat prüft uebergabe.py", 'if not exist "uebergabe.py"' in f.read())

print("2) Knopf „Mit Cloud abgleichen …“ im Fenster „Alben“")
bilder = os.path.join(tmp, "Fotos", "Urlaub")
os.makedirs(bilder)
dialoge, meldungen, geschrieben, adressen, gestartet = [], [], [], [], []
antwort = {"wert": "hin"}
_alt_wk, _alt_info, _alt_err, _alt_adr = GD.waehle_knopf, GA.messagebox.showinfo, GA.messagebox.showerror, \
    GA.gui_system.oeffne_adresse
_alt_warn = GA.messagebox.showwarning


def _waehle(eltern, text, optionen, **k):
    dialoge.append((text, [o[1] for o in optionen], k.get("abschnitte")))
    return antwort["wert"]


GD.waehle_knopf = _waehle
GA.messagebox.showinfo = lambda *a, **k: meldungen.append(("info", a[1]))
GA.messagebox.showwarning = lambda *a, **k: meldungen.append(("warn", a[1]))
GA.messagebox.showerror = lambda *a, **k: meldungen.append(("fehler", a[1]))
GA.gui_system.oeffne_adresse = lambda url: adressen.append(url)


class _Lauf:
    an = False

    def laeuft(self):
        return self.an


editor = types.SimpleNamespace(start=bilder, aenderung={}, app=types.SimpleNamespace(lauf=_Lauf()),
                               schreiben=lambda **k: geschrieben.append(k))
fenster = types.SimpleNamespace(editor=editor, fenster=root, schluessel_aus_eingabe=lambda: "Italien 2024")
exe = os.path.join(tmp, "Fotiqueta Albums", "Fotiqueta-Albums.exe")


def _senden(*a, **k):
    return UG.senden(*a, starten=lambda befehl: gestartet.append(befehl), **k)


try:
    editor.app.lauf.an = True
    check("Schreibt Fotiqueta gerade: gelber Hinweis (nicht ausgeführt), nichts übergeben",
          GA.AlbenFenster.mit_cloud(fenster, exe=exe, senden=_senden) is None and not gestartet and meldungen
          and meldungen[0][0] == "warn", meldungen)
    editor.app.lauf.an = False
    meldungen.clear()

    editor.aenderung = {os.path.join(bilder, "a.jpg"): {}, os.path.join(bilder, "b.jpg"): {}}
    antwort["wert"] = "schreiben"
    erg = GA.AlbenFenster.mit_cloud(fenster, exe=exe, senden=_senden)
    check("Vorgemerkte Änderungen: erst schreiben (Albums liest die Fotos), nichts übergeben",
          erg is None and not gestartet and geschrieben == [{"alle": True}] and "2" in dialoge[-1][0], (erg, geschrieben))
    antwort["wert"] = None
    geschrieben.clear()
    GA.AlbenFenster.mit_cloud(fenster, exe=exe, senden=_senden)
    check("… Abbrechen: nichts geschrieben, nichts übergeben", not geschrieben and not gestartet)
    editor.aenderung = {}

    _alt_exe = GA.ft_verknuepfung.albums_exe
    GA.ft_verknuepfung.albums_exe = lambda ordner=None: None
    antwort["wert"] = "installieren"
    GA.AlbenFenster.mit_cloud(fenster, senden=_senden)
    GA.ft_verknuepfung.albums_exe = _alt_exe
    check("Fotiqueta Albums fehlt: „Installieren …“ öffnet die Download-Seite",
          adressen == [ft.ALBUMS_URL] and not gestartet, adressen)

    for ziel in ("hin", "zurueck", "google"):
        gestartet.clear()
        dialoge.clear()
        antwort["wert"] = ziel
        erg = GA.AlbenFenster.mit_cloud(fenster, exe=exe, senden=_senden)
        with open(UG.eingang("albums"), encoding="utf-8") as f:
            roh = f.read()
        daten = json.loads(roh)
        check(f"„{ziel}“: übergeben an Fotiqueta Albums (Eingang + Start mit --ordner/--ziel)",
              erg == ziel and daten["ordner"] == bilder and daten["ziel"] == ziel and daten["von"] == "fotiqueta"
              and gestartet and gestartet[0][0] == exe and gestartet[0][1:5] == ["--ordner", bilder, "--ziel", ziel],
              (erg, daten, gestartet))
        check(f"„{ziel}“: nur erlaubte Felder, Album mitgegeben", set(daten) <= set(UG.FELDER)
              and daten.get("album") == "Italien 2024", daten)
        check(f"„{ziel}“: Auswahl bietet genau die drei Richtungen", dialoge[-1][1] == ["hin", "zurueck", "google", None],
              dialoge[-1][1])
        os.remove(UG.eingang("albums"))
    check("Rückfrage nennt den Ordner und dass nur er übergeben wird",
          any(a == "ordnerliste" and t == [bilder] for a, t in dialoge[-1][2])
          and any(a == "klein" for a, _ in dialoge[-1][2]), dialoge[-1][2])

    antwort["wert"] = None
    gestartet.clear()
    check("Abbrechen bei der Richtung: nichts übergeben",
          GA.AlbenFenster.mit_cloud(fenster, exe=exe, senden=_senden) is None and not gestartet
          and not os.path.exists(UG.eingang("albums")))

    antwort["wert"] = "hin"
    meldungen.clear()

    def _kaputt(*a, **k):
        raise OSError("Zugriff verweigert")
    check("Start schlägt fehl: Fehlermeldung statt Absturz",
          GA.AlbenFenster.mit_cloud(fenster, exe=exe, senden=_kaputt) is None and meldungen
          and meldungen[-1][0] == "fehler" and "Zugriff verweigert" in meldungen[-1][1], meldungen)
finally:
    GD.waehle_knopf, GA.messagebox.showinfo, GA.messagebox.showerror, GA.gui_system.oeffne_adresse = \
        _alt_wk, _alt_info, _alt_err, _alt_adr
    GA.messagebox.showwarning = _alt_warn
with open(os.path.join(paket, "gui_alben.py"), encoding="utf-8") as f:
    _ga = f.read()
check("Knopf im Fenster „Alben“ mit Hinweis", 'command=self.mit_cloud' in _ga and '"knoepfe", "cloud", "hinweis"' in _ga)
check("Fenster „Alben“ übergibt nur über uebergabe.senden", _ga.count("uebergabe.senden") == 1
      and not any(w in _ga for w in ("passwort", "tresor", "server")))

print("3) Empfang: Fotiqueta Albums übergibt einen Bilderordner")
geoeffnet = []
app = types.SimpleNamespace(root=root, tageditor_oeffnen=lambda ordner=None, **k: geoeffnet.append(ordner) or "editor")
app.uebergabe_anwenden = lambda d: GH.App.uebergabe_anwenden(app, d)
app._uebergabe_horchen = lambda: None
_alt_after = root.after
root.after = lambda ms, f=None, *a: None                            # kein weiteres Horchen im Test
try:
    check("Übergabe öffnet den Tag-Editor mit dem Ordner", GH.App.uebergabe_anwenden(app, {"ordner": bilder})
          == "editor" and geoeffnet == [bilder], geoeffnet)
    geoeffnet.clear()
    UG.ablegen(UG.bauen("albums", "fotiqueta", bilder, "editor"), "fotiqueta")
    _alt_grab = root.grab_current
    root.grab_current = lambda: "rueckfrage"
    GH.App._uebergabe_horchen(app)
    check("Offene Rückfrage: Übergabe wartet im Eingang", not geoeffnet and os.path.exists(UG.eingang("fotiqueta")))
    root.grab_current = _alt_grab
    GH.App._uebergabe_horchen(app)
    check("Offenes Fenster holt die Übergabe ab und löscht den Eingang",
          geoeffnet == [bilder] and not os.path.exists(UG.eingang("fotiqueta")), geoeffnet)
    geoeffnet.clear()
    alt = UG.bauen("albums", "fotiqueta", bilder, "editor")
    alt["zeit"] = time.time() - UG.GUELTIG - 5
    with open(UG.eingang("fotiqueta"), "w", encoding="utf-8") as f:     # ablegen nähme sie gar nicht erst an
        json.dump(alt, f)
    GH.App._uebergabe_horchen(app)
    check("Zu alte Übergabe wird verworfen", not geoeffnet and not os.path.exists(UG.eingang("fotiqueta")), geoeffnet)
    with open(UG.eingang("fotiqueta"), "w", encoding="utf-8") as f:
        json.dump(dict(UG.bauen("albums", "fotiqueta", bilder, "editor"), passwort="app-passwort-123"), f)
    GH.App._uebergabe_horchen(app)
    check("Übergabe mit Passwort-Feld wird nicht angenommen", not geoeffnet and not os.path.exists(UG.eingang("fotiqueta")))
finally:
    root.after = _alt_after

print("4) Start mit --ordner: kein Hinweis „bereits geöffnet“")
gesehen, gebaut = [], []
_alt = (gui.programm_sperre_erwerben, gui.vorhandenes_fenster_zeigen, gui.hinweis_im_vordergrund, gui.App, sys.argv)
try:
    gui.programm_sperre_erwerben = lambda pfad=None: "laeuft"
    gui.vorhandenes_fenster_zeigen = lambda: True
    gui.hinweis_im_vordergrund = lambda titel, text: gesehen.append(text)
    gui.App = lambda *a, **k: gebaut.append(k)
    sys.argv = ["Fotiqueta.exe", "--ordner", bilder, "--ziel", "editor"]
    gui.starte_gui()
    check("Fotiqueta schon offen + Übergabe: kein Hinweis, kein zweites Fenster", not gesehen and not gebaut,
          (gesehen, gebaut))
    sys.argv = ["Fotiqueta.exe"]
    gui.starte_gui()
    check("… ohne Übergabe weiter der Hinweis „bereits geöffnet“", len(gesehen) == 1 and not gebaut, gesehen)
    with open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8") as f:
        _fq = f.read()
    check("Erster Start reicht die Übergabe an das Hauptfenster weiter",
          'uebergabe.argumente(sys.argv[1:], "fotiqueta", "albums")' in _fq
          and "gui_haupt.App(root, uebergabe_start=start)" in _fq)
    sys.argv = ["Fotiqueta.exe", "--ordner", bilder, "--server", "cloud.example.org"]
    check("Befehlszeile mit fremdem Schalter (--server) wird nicht angenommen",
          UG.argumente(sys.argv[1:], "fotiqueta", "albums") is None)
finally:
    gui.programm_sperre_erwerben, gui.vorhandenes_fenster_zeigen, gui.hinweis_im_vordergrund, gui.App, sys.argv = _alt

print("5) Gemeinsame Schreibsperre beim Schreiben von Tags")
ablauf = []


class _Sperre:
    def __init__(self, warten=None, stopp=None, abbruch=None, name=None):
        self.warten, self.stopp, self.abbruch = warten, stopp, abbruch

    def __enter__(self):
        ablauf.append("sperre")
        return self

    def __exit__(self, *_):
        ablauf.append("frei")
        return False


_alt_sp, _alt_run = UG.Schreibsperre, FX.run_exiftool
try:
    UG.Schreibsperre = _Sperre
    FX.run_exiftool = lambda args, timeout=None, abbruch=None: (ablauf.append("exiftool"),
                                                                 types.SimpleNamespace(returncode=0, stdout="1 image files updated", stderr=""))[1]
    bild = os.path.join(tmp, "bild.jpg")
    with open(bild, "wb") as f:
        f.write(b"x" * 10)
    FX.schreibe_mit_exiftool(["-XMP:Subject=Test", bild], bild)
    check("ExifTool schreibt nur unter der Sperre", ablauf[:3] == ["sperre", "exiftool", "frei"], ablauf)
    ablauf.clear()
    quelle_ = os.path.join(tmp, "sicherung.jpg")
    with open(quelle_, "wb") as f:
        f.write(b"alt")
    FB._kopiere_zurueck(quelle_, bild)
    with open(bild, "rb") as f:
        check("Sicherung zurücknehmen ersetzt das Foto unter der Sperre", ablauf == ["sperre", "frei"]
              and f.read() == b"alt", ablauf)
finally:
    UG.Schreibsperre, FX.run_exiftool = _alt_sp, _alt_run
check("Stopp beim Warten: eigener Fehler mit Text (Foto bleibt unverändert)",
      "Fotiqueta Albums" in str(FX.WartenAufAlbumsGestoppt()) or "Albums" in str(FX.WartenAufAlbumsGestoppt()),
      str(FX.WartenAufAlbumsGestoppt()))
_s = FX.schreib_sperre()
check("Sperre mit gemeinsamem Namen, Stopp über „Stoppen“",
      _s.name == UG.SPERRE == "Local\\Fotiqueta-Tags-schreiben" and _s.abbruch is FX.WartenAufAlbumsGestoppt)

if os.name == "nt":
    print("6) Windows: echtes Mutex - Fotiqueta wartet, solange Fotiqueta Albums schreibt")
    zeilen = []
    _alt_zeile, _alt_run = ft_ausgabe.zeile, FX.run_exiftool
    gehalten, los = threading.Event(), threading.Event()

    def albums_schreibt():
        with UG.Schreibsperre():
            gehalten.set()
            los.wait(10)

    try:
        ft_ausgabe.zeile = lambda text, **k: zeilen.append(str(text))
        FX.run_exiftool = lambda args, timeout=None, abbruch=None: (zeilen.append("exiftool"),
                                                                     types.SimpleNamespace(returncode=0, stdout="1 image files updated",
                                                                                           stderr=""))[1]
        t = threading.Thread(target=albums_schreibt)
        t.start()
        gehalten.wait(5)
        E.ABBRUCH_ANGEFORDERT = False
        threading.Timer(1.5, lambda: setattr(E, "ABBRUCH_ANGEFORDERT", True)).start()
        try:
            FX.schreibe_mit_exiftool(["-XMP:Subject=Test", bild], bild)
            check("Stoppen während Albums schreibt: Abbruch", False)
        except FX.WartenAufAlbumsGestoppt:
            check("Stoppen während Albums schreibt: Abbruch, ExifTool nicht gestartet", "exiftool" not in zeilen, zeilen)
        check("Meldung „Fotiqueta Albums schreibt gerade …“ (einmal)",
              sum("Fotiqueta Albums" in z for z in zeilen) == 1, zeilen)
        E.ABBRUCH_ANGEFORDERT = False
        zeilen.clear()
        threading.Timer(1.0, los.set).start()
        start = time.monotonic()
        FX.schreibe_mit_exiftool(["-XMP:Subject=Test", bild], bild)
        check("Nach dem Freigeben schreibt Fotiqueta", "exiftool" in zeilen and time.monotonic() - start >= 0.8,
              (zeilen, time.monotonic() - start))
        t.join(5)
    finally:
        ft_ausgabe.zeile, FX.run_exiftool = _alt_zeile, _alt_run
        E.ABBRUCH_ANGEFORDERT = False
        los.set()

print("Schritt 565: meldet Windows beim Warten einen Fehler, geht es ohne Sperre weiter statt endlos zu kreisen")
import ctypes


class _Windows:
    """Nachgestelltes kernel32: WaitForSingleObject liefert die Antworten der Reihe nach, danach immer die letzte."""
    def __init__(self, *antworten):
        self.antworten, self.rufe, self.zu, self.frei = list(antworten), 0, 0, 0
        self.CreateMutexW = _Ruf(lambda *a: 4711)

    def WaitForSingleObject(self, griff, ms):
        self.rufe += 1
        if self.rufe > 50:
            raise AssertionError("Endlosschleife")
        return self.antworten.pop(0) if len(self.antworten) > 1 else self.antworten[0]

    def CloseHandle(self, griff):
        self.zu += 1

    def ReleaseMutex(self, griff):
        self.frei += 1


class _Ruf:
    def __init__(self, f):
        self.f = f

    def __call__(self, *a):
        return self.f(*a)


_da, _windll, _os = hasattr(ctypes, "windll"), getattr(ctypes, "windll", None), UG.os
UG.os = types.SimpleNamespace(name="nt")
try:
    for name, antworten, rufe, gewartet, frei in (("sofort frei", (0,), 1, 0, 1), ("Fehler sofort", (-1,), 1, 0, 0),
                                                  ("erst belegt, dann Fehler", (0x102, 0x102, -1), 3, 1, 0),
                                                  ("erst belegt, dann frei", (0x102, 0), 2, 1, 1), ("anderes abgestürzt", (0x80,), 1, 0, 1)):
        k = _Windows(*antworten)
        ctypes.windll = types.SimpleNamespace(kernel32=k)
        gemeldet = []
        try:
            with UG.Schreibsperre(warten=lambda: gemeldet.append(1)):
                drin = True
        except AssertionError as e:
            drin = str(e)
        check(f"{name}: geschrieben, Griff einmal geschlossen", drin is True and (k.rufe, len(gemeldet), k.frei, k.zu) == (rufe, gewartet, frei, 1),
              (drin, k.rufe, len(gemeldet), k.frei, k.zu))
finally:
    UG.os = _os
    if _da:
        ctypes.windll = _windll
    else:
        del ctypes.windll

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
