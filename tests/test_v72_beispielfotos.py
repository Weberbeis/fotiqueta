# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 296: Beispielfotos herunterladen/löschen (ft_beispielfotos + Knöpfe unter „Technik & System“).
# Kein Internet: der Download wird nachgestellt. Kein echter Papierkorb: ersetzt durch Löschen im Temp-Ordner.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, re, json, time, shutil, hashlib, zipfile, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
B = sys.modules["ft_beispielfotos"]
tmp = tempfile.mkdtemp()


def test_zip(fotos=3, extra=None):
    """Kleines ZIP im Aufbau des echten: Fotiqueta_Beispielfotos/LIESMICH.txt + Unterordner mit JPEGs."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in B.KENNDATEIEN:
            z.writestr(zipfile.ZipInfo(f"{B.ORDNER_NAME}/{n}", (2026, 1, 1, 0, 0, 0)), "Beispielfotos")
        for i in range(fotos):
            z.writestr(zipfile.ZipInfo(f"{B.ORDNER_NAME}/2026 Prag/IMG_{i}.jpg", (2026, 6, 6, 8, 31, 0)),
                       b"\xff\xd8\xff\xe0" + bytes(100) + b"\xff\xd9")
        for name in extra or ():
            z.writestr(name, "x")
    return buf.getvalue()


class Antwort(io.BytesIO):
    def __init__(self, daten, url):
        super().__init__(daten)
        self.url = url

    def geturl(self):
        return self.url


def verbindung(daten, url="https://objects.githubusercontent.com/datei"):
    gesehen = {}

    def oeffnen(anfrage, timeout=None):
        gesehen["ua"], gesehen["url"] = anfrage.get_header("User-agent"), anfrage.full_url
        return Antwort(daten, url)
    oeffnen.gesehen = gesehen
    return oeffnen


print("1) Feste Werte")
check("Adresse: Release „beispielfotos“ im GitHub-Projekt",
      B.adresse() == ft.PROJEKT_URL + "/releases/download/beispielfotos/Fotiqueta_Beispielfotos.zip", B.adresse())
check("Prüfsumme: 64 Hex-Zeichen", re.fullmatch(r"[0-9a-f]{64}", B.SHA256), B.SHA256)
check("Größe und Anzahl plausibel (10–100 MB, 42 Fotos)",
      10 << 20 < B.GROESSE < 100 << 20 and B.ANZAHL_FOTOS == 42, (B.GROESSE, B.ANZAHL_FOTOS))
check("Nicht in der Fassade des Kerns (nur ft_beispielfotos.NAME)", B not in ft._MODULE)
check("Dokumente-Ordner (oder Benutzerordner) bestimmt", bool(B.dokumente_ordner()), B.dokumente_ordner())
check("Ziel: <Dokumente>\\Fotiqueta_Beispielfotos",
      B.ziel_ordner() == os.path.join(B.dokumente_ordner(), "Fotiqueta_Beispielfotos"), B.ziel_ordner())

print("2) Herunterladen, prüfen, entpacken")
daten = test_zip()
sha = hashlib.sha256(daten).hexdigest()
basis = os.path.join(tmp, "Dokumente")
v = verbindung(daten)
ordner, anzahl = B.holen(basis, sha256=sha, oeffnen=v)
check("3 Fotos entpackt nach <basis>\\Fotiqueta_Beispielfotos",
      anzahl == 3 and ordner == os.path.join(basis, B.ORDNER_NAME), (ordner, anzahl))
check("Anfrage an die feste Adresse mit Programmkennung",
      v.gesehen.get("url") == B.adresse() and str(v.gesehen.get("ua", "")).startswith("Fotiqueta/"), v.gesehen)
check("Keine Reste (ZIP-Datei, Hilfsordner)", os.listdir(basis) == [B.ORDNER_NAME], os.listdir(basis))
check("Ordner wird erkannt", B.vorhanden(ordner))
foto = os.path.join(ordner, "2026 Prag", "IMG_0.jpg")
check("Dateidatum = Datum im ZIP (Aufnahmedatum)", time.localtime(os.path.getmtime(foto))[:5] == (2026, 6, 6, 8, 31),
      time.localtime(os.path.getmtime(foto)))
try:
    B.holen(basis, sha256=sha, oeffnen=verbindung(daten))
    check("Zweites Holen ohne Löschen: Fehler „vorhanden“", False)
except B.BeispielfotosFehler as e:
    check("Zweites Holen ohne Löschen: Fehler „vorhanden“", e.schluessel == "vorhanden", e.schluessel)

kaputt = bytearray(daten); kaputt[len(kaputt) // 2] ^= 1
for name, d, url, prs, erwartet in (
        ("falsche Prüfsumme", bytes(kaputt), None, sha, "pruefsumme"),
        ("Weiterleitung auf http", daten, "http://example.com/x", sha, "adresse")):
    b2 = tempfile.mkdtemp(dir=tmp)
    try:
        B.holen(b2, sha256=prs, oeffnen=verbindung(d, url or "https://objects.githubusercontent.com/datei"))
        check(f"{name}: abgelehnt", False)
    except B.BeispielfotosFehler as e:
        check(f"{name}: abgelehnt, nichts gespeichert", e.schluessel == erwartet and os.listdir(b2) == [],
              (e.schluessel, os.listdir(b2)))
zu_gross = os.path.join(tmp, "gross.zip")
try:
    B.herunterladen(zu_gross, sha256=sha, max_bytes=len(daten), oeffnen=verbindung(daten + b"x"))
    check("Größer als erwartet: abgebrochen", False)
except B.BeispielfotosFehler as e:
    check("Größer als erwartet: abgebrochen, Datei weg", e.schluessel == "zu_gross" and not os.path.exists(zu_gross),
          e.schluessel)
try:
    B.herunterladen(os.path.join(tmp, "x.zip"), url="http://github.com/x.zip")
    check("Nur https-Adressen", False)
except B.BeispielfotosFehler as e:
    check("Nur https-Adressen", e.schluessel == "adresse")
for name, eintrag in (("Ausbruch mit ..", f"{B.ORDNER_NAME}/../../boese.txt"), ("fremder Ordner", "Anderes/a.jpg"),
                      ("Programmdatei", f"{B.ORDNER_NAME}/a.exe"), ("absoluter Pfad", "/boese.txt"),
                      ("Laufwerk", "C:/boese.txt")):
    d = test_zip(1, [eintrag])
    b2 = tempfile.mkdtemp(dir=tmp)
    try:
        B.holen(b2, sha256=hashlib.sha256(d).hexdigest(), oeffnen=verbindung(d))
        check(f"ZIP mit {name}: abgelehnt", False)
    except B.BeispielfotosFehler as e:
        check(f"ZIP mit {name}: abgelehnt, nichts entpackt", e.schluessel == "zip_inhalt" and os.listdir(b2) == [],
              (e.schluessel, os.listdir(b2)))

print("3) Löschen nur des Beispielordners")
korb = []
def papierkorb(p):
    korb.append(p); shutil.rmtree(p)
fremd = os.path.join(tmp, "Bilder"); os.makedirs(fremd); open(os.path.join(fremd, "LIESMICH.txt"), "w").close()
ohne = os.path.join(tmp, "x", B.ORDNER_NAME); os.makedirs(ohne)
for name, p in (("anderer Ordner mit LIESMICH", fremd), ("gleicher Name ohne LIESMICH", ohne)):
    try:
        B.loeschen(p, papierkorb=papierkorb)
        check(f"Verweigert: {name}", False)
    except B.BeispielfotosFehler as e:
        check(f"Verweigert: {name}", e.schluessel == "nicht_beispielordner" and not korb and os.path.isdir(p))
B.loeschen(ordner, papierkorb=papierkorb)
check("Beispielordner in den Papierkorb", korb == [ordner] and not os.path.exists(ordner), korb)
os.makedirs(ordner); open(os.path.join(ordner, "README.txt"), "w").close()
try:
    B.loeschen(ordner, papierkorb=lambda p: None)
    check("Ordner noch da: Fehler", False)
except B.BeispielfotosFehler as e:
    check("Ordner noch da: Fehler „nicht_geloescht“", e.schluessel == "nicht_geloescht")
shutil.rmtree(ordner)
if os.name != "nt":
    try:
        B.in_papierkorb(fremd)
        check("Papierkorb nur unter Windows", False)
    except B.BeispielfotosFehler as e:
        check("Papierkorb nur unter Windows", e.schluessel == "papierkorb")

print("4) Texte: jede Fehlermeldung mit ihren Platzhaltern in de/en/es")
quelle = open(os.path.join(paket, "ft_beispielfotos.py"), encoding="utf-8").read()
schluessel = set(re.findall(r'BeispielfotosFehler\("(\w+)"', quelle))
check("Fehler-Schlüssel gefunden", {"pruefsumme", "zip_inhalt", "nicht_beispielordner"} <= schluessel, schluessel)
for s in ("de", "en", "es"):
    texte = json.load(open(os.path.join(paket, "sprachen", s, "haupt.json"), encoding="utf-8"))["beispielfotos"]["fehler"]
    fehlt = sorted(schluessel - set(texte) - {"verbindung", "allgemein"})
    check(f"{s}: Text für jeden Fehler-Schlüssel", not fehlt and {"verbindung", "allgemein"} <= set(texte), fehlt)
    for k in schluessel & set(texte):
        alle = set()                                   # Platzhalter, die irgendwo mit diesem Schlüssel mitkommen
        for m in re.finditer(r'BeispielfotosFehler\("' + k + r'"([^)]*)\)', quelle):
            alle |= set(re.findall(r"(\w+)=", m.group(1)))
        platz = set(re.findall(r"\{(\w+)\}", texte[k]))
        check(f"{s}: „{k}“ nutzt nur mitgegebene Platzhalter", platz <= alle, (platz, alle))

print("5) Oberfläche: Knöpfe unter „Technik & System“")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    root = None
    print(f"  (Oberfläche übersprungen: kein Fenster möglich - {e})")
if root is not None:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.lade_modelle = lambda url: []
    meldungen, fragen, wahlen = [], [], []
    antwort = [True]
    gui.messagebox.askyesno = lambda *a, **k: (fragen.append(a[1] if len(a) > 1 else ""), antwort[0])[1]
    gui.messagebox.showinfo = lambda *a, **k: meldungen.append("INFO: " + (a[1] if len(a) > 1 else ""))
    gui.messagebox.showwarning = gui.messagebox.showinfo
    gui.messagebox.showerror = lambda *a, **k: meldungen.append("FEHLER: " + (a[1] if len(a) > 1 else ""))
    knopf_wahl = ["bilder"]
    def waehle_attrappe(eltern, text, optionen, **k):
        wahlen.append((k.get("kopf"), [o[1] for o in optionen]))
        return knopf_wahl[0]
    gui.waehle_knopf = waehle_attrappe
    geoeffnet = []
    gui.oeffne = lambda p: geoeffnet.append(p)
    pf = os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json")
    os.makedirs(os.path.dirname(pf))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.beispielfotos_basis = os.path.join(tmp, "Dokumente_gui")
    app.beispielfotos_knoepfe_zeigen()
    k = app.programm_knoepfe
    check("Zeile „Beispielfotos:“ mit „Herunterladen …“ und „Löschen …“",
          app.programm_gruppen["gruppe_beispielfotos"].cget("text") == "Beispielfotos:"
          and k["beispiel_holen"].cget("text") == "Herunterladen …" and k["beispiel_loeschen"].cget("text") == "Löschen …",
          (k.get("beispiel_holen") and k["beispiel_holen"].cget("text")))
    check("„löschen“ ausgegraut, solange keine Beispielfotos da sind", not k["beispiel_loeschen"].aktiv)
    # Download nachstellen: holen() bekommt ein kleines ZIP ohne Internet
    gui_zip = test_zip(2)
    echt_laden = B.herunterladen
    B.herunterladen = lambda ziel, **kw: open(ziel, "wb").write(gui_zip)
    antwort[0] = False
    check("Rückfrage abgelehnt: nichts geladen", app.beispielfotos_holen() is None
          and not os.path.exists(B.ziel_ordner(app.beispielfotos_basis)) and fragen, fragen[-1:])
    check("… Rückfrage nennt Anzahl, Quelle und Ziel",
          "42" in fragen[-1] and "GitHub" in fragen[-1] and "Fotiqueta_Beispielfotos" in fragen[-1], fragen[-1:])
    antwort[0] = True
    ordner = app.beispielfotos_holen()
    check("Herunterladen: Ordner mit 2 Fotos, Abschluss mit „Als Bilderordner wählen“",
          ordner and B.anzahl_fotos(ordner) == 2 and wahlen and wahlen[-1][1] == ["bilder", "oeffnen", None],
          (ordner, wahlen[-1:]))
    check("… als Bilderordner übernommen und gespeichert", app.vars["BILD_ORDNER"].get() == ordner
          and json.load(open(pf, encoding="utf-8")).get("BILD_ORDNER") == ordner, app.vars["BILD_ORDNER"].get())
    check("… „löschen“ jetzt bedienbar", k["beispiel_loeschen"].aktiv)
    # schon vorhanden: „Ordner öffnen“ statt neu laden
    knopf_wahl[0] = "oeffnen"
    check("Schon vorhanden: „Ordner öffnen“ öffnet nur", app.beispielfotos_holen() is None and geoeffnet[-1:] == [ordner]
          and wahlen[-1][1] == ["oeffnen", "neu", None], (geoeffnet, wahlen[-1:]))
    # Löschen mit Papierkorb-Ersatz
    echt_korb = B.in_papierkorb
    B.in_papierkorb = lambda p: (korb.append(p), shutil.rmtree(p))
    antwort[0] = False
    check("Löschen abgelehnt: Ordner bleibt", app.beispielfotos_loeschen() is None and os.path.isdir(ordner))
    check("… Rückfrage nennt den Sicherungsordner", "Sicherungsordner" in fragen[-1], fragen[-1:])
    antwort[0] = True
    check("Löschen: in den Papierkorb, Meldung, „löschen“ wieder ausgegraut",
          app.beispielfotos_loeschen() is True and not os.path.exists(ordner) and korb[-1] == ordner
          and "Papierkorb" in meldungen[-1] and not k["beispiel_loeschen"].aktiv, (meldungen[-1:], korb[-1:]))
    # Fehler beim Laden: verständliche Meldung, nichts angelegt
    def kaputt_laden(ziel, **kw):
        raise B.BeispielfotosFehler("pruefsumme")
    B.herunterladen = kaputt_laden
    check("Falsche Prüfsumme: Fehlermeldung, kein Ordner", app.beispielfotos_holen() is None
          and meldungen[-1].startswith("FEHLER: Die Prüfsumme stimmt nicht")
          and not os.path.exists(B.ziel_ordner(app.beispielfotos_basis)), meldungen[-1:])
    import urllib.error
    def nicht_da(ziel, **kw):
        raise urllib.error.HTTPError(B.adresse(), 404, "Not Found", None, None)
    B.herunterladen = nicht_da
    app.beispielfotos_holen()
    check("Release fehlt (404): „GitHub ist nicht erreichbar“", meldungen[-1].startswith("FEHLER: GitHub ist nicht erreichbar"),
          meldungen[-1:])
    B.herunterladen, B.in_papierkorb = echt_laden, echt_korb
    fenster.destroy(); root.destroy()

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
