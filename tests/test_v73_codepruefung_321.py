# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 321: Funde der Code-Prüfung vom 11.12.2026 (Papierkorb auf Laufwerken ohne Papierkorb, Beispielfotos erst
# nach erfolgreichem Download ersetzen, Sicherungsordner im Tag-Editor, Wettläufe der Hintergrund-Abfragen).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, shutil, hashlib, zipfile, tempfile, inspect, importlib, importlib.util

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
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec)
sys.modules["Fotiqueta_kern"] = ft
spec.loader.exec_module(ft)
sys.path.insert(0, paket)
B = sys.modules["ft_beispielfotos"]
TE = sys.modules["ft_tageditor"]
E = sys.modules["ft_einstellungen"]
db = importlib.import_module("dateinamen_bereinigen")
fb = importlib.import_module("foto_backups")
tmp = tempfile.mkdtemp()


def quelltext(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


print("1) Papierkorb: auf Laufwerken ohne Papierkorb nie still endgültig löschen")
for name, funk in (("dateinamen_bereinigen._papierkorb_einmal", db._papierkorb_einmal), ("foto_backups.in_papierkorb",
                                                                              fb.in_papierkorb),
                   ("ft_beispielfotos.in_papierkorb", B.in_papierkorb)):
    q = inspect.getsource(funk)
    check(f"{name}: FOF_WANTNUKEWARNING (0x4000) gesetzt",
          "0x4000" in q and q.count("FOF_WANTNUKEWARNING") >= 2, name)

print("2) Beispielfotos neu holen: alter Ordner erst nach erfolgreichem Download in den Papierkorb")


def test_zip(fotos):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in B.KENNDATEIEN:
            z.writestr(zipfile.ZipInfo(f"{B.ORDNER_NAME}/{n}", (2026, 1, 1, 0, 0, 0)), "Beispielfotos")
        for i in range(fotos):
            z.writestr(zipfile.ZipInfo(f"{B.ORDNER_NAME}/2026 Prag/IMG_{i}.jpg", (2026, 6, 6, 8, 31, 0)),
                       b"\xff\xd8\xff\xe0" + bytes(100) + b"\xff\xd9")
    return buf.getvalue()


class Antwort(io.BytesIO):
    def geturl(self):
        return "https://objects.githubusercontent.com/datei"


def verbindung(daten):
    return lambda anfrage, timeout=None: Antwort(daten)


basis = os.path.join(tmp, "Dokumente")
d2, d3 = test_zip(2), test_zip(3)
ordner, n = B.holen(basis, sha256=hashlib.sha256(d2).hexdigest(), oeffnen=verbindung(d2))
check("erster Download: 2 Fotos", n == 2 and B.vorhanden(ordner), (ordner, n))
korb = []
echt_korb = B.in_papierkorb
B.in_papierkorb = lambda p: (korb.append(p), shutil.rmtree(p))
try:
    try:
        B.holen(basis, sha256="0" * 64, oeffnen=verbindung(d3), ersetzen=True)
        fehler = None
    except B.BeispielfotosFehler as e:
        fehler = e.schluessel
    check("Download scheitert (Prüfsumme): alte Beispielfotos bleiben, nichts im Papierkorb",
          fehler == "pruefsumme" and B.anzahl_fotos(ordner) == 2 and not korb, (fehler, korb))
    check("… keine Reste (Hilfsordner, ZIP) im Dokumente-Ordner", os.listdir(basis) == [B.ORDNER_NAME],
          os.listdir(basis))
    ordner2, n2 = B.holen(basis, sha256=hashlib.sha256(d3).hexdigest(), oeffnen=verbindung(d3), ersetzen=True)
    check("Download gelingt: neue Fotos am selben Platz, alter Ordner im Papierkorb",
          ordner2 == ordner and n2 == 3 and B.anzahl_fotos(ordner) == 3 and korb == [ordner], (ordner2, n2, korb))
    check("… keine Reste im Dokumente-Ordner", os.listdir(basis) == [B.ORDNER_NAME], os.listdir(basis))
    try:
        B.holen(basis, sha256=hashlib.sha256(d3).hexdigest(), oeffnen=verbindung(d3))
        fehler = None
    except B.BeispielfotosFehler as e:
        fehler = e.schluessel
    check("ohne ersetzen bleibt es bei „vorhanden“", fehler == "vorhanden", fehler)
finally:
    B.in_papierkorb = echt_korb
q = quelltext("gui_datenpflege.py")
check("Oberfläche löscht nicht mehr vor dem Download (holen mit ersetzen)",
      "ersetzen=ersetzen" in q and "lambda: bf.loeschen(ziel))\n            if fehler" not in q)

print("3) Tag-Editor: Sicherungsordner zählt nie mit")
archiv = os.path.join(tmp, "Archiv")
sicherung = os.path.join(archiv, "Sicherung")
for p in (os.path.join(archiv, "2026", "a.jpg"), os.path.join(sicherung, "b.jpg"),
          os.path.join(sicherung, "Laeufe", "x", "c.jpg")):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").close()
alt_sicherung = E.SICHERUNG_ORDNER
E.SICHERUNG_ORDNER = sicherung
try:
    namen = sorted(os.path.basename(p) for p in TE.editor_dateien(archiv, True))
    check("Archiv mit Unterordnern: nur a.jpg (Sicherungsordner samt Dateien direkt darin übersprungen)",
          namen == ["a.jpg"], namen)
    check("Sicherungsordner direkt geöffnet: keine Fotos", TE.editor_dateien(sicherung, True) == [],
          TE.editor_dateien(sicherung, True))
    check("… auch ohne Unterordner", TE.editor_dateien(sicherung, False) == [])
finally:
    E.SICHERUNG_ORDNER = alt_sicherung

print("4) Hintergrund-Abfragen: nur das neueste Ergebnis, nie mehrere Durchsuchungen zugleich")
q = quelltext("gui_seite_taggen.py")
check("KI auswählen: Antworten je Anfrage-Nummer (veraltete Antwort verdrängt die neue nicht)",
      'anfrage["erg"][nr] = erg' in q and "def abholen(nr):" in q)
q = quelltext("gui_haupt.py")
check("Server-Prüfung im Kopf: nur die neueste zeigt ihr Ergebnis",
      "nr == self._pruef_nr and self.zeige_status" in q
      or "if nr == self._pruef_nr:\n                self.zeige_status" in q)     # Schritt 390: Abholen im Hauptthread
check("Seitenleiste: läuft schon eine Durchsuchung, wird danach einmal neu geprüft",
      "_wf_laeuft" in q and "_wf_nochmal" in q and "_wf_ergebnis" not in q)
q = quelltext("gui_tageditor.py")
check("Tag-Editor: ein Lader für die Vorschaubilder beim paketweisen Einlesen",
      "def _thumbs_dazu" in q and "self._thumbs_dazu(fehlen, K)" in q)
check("Tag-Editor: „Nur diesen Ordner“ mit offenen Änderungen bleibt nicht hängen",
      "if self.aenderung and not self.verwerfen_fragen():\n                    self.lesen_abbrechen()" in q)
check("Tag-Editor: nach „Einlesen abbrechen“ Vorschläge aus den gelesenen Fotos",
      "self.vokabular_bauen()\n        self.kacheln_zeichnen()" in q)
q = quelltext("gui_seite_einstellungen.py")
check("Ordner-Angaben: scheitert das Speichern in der Rückfrage, bleiben Fenster und Eingaben",
      "return speichern()" in q and "return True\n\n        def entfernen" in q)

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
