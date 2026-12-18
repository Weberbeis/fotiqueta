# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 456 (Nutzer 18.12.2026): Läufe, in denen „Fotiqueta Albums“ ein Album umbenannt und dabei auch Nextcloud oder die
# Ordner-Angaben geändert hat, nimmt Fotiqueta nicht zurück (nur die Fotos gingen zurück) - es verweist auf das Programm.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util, io, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

M = sys.modules
SI, fb, GS = M["ft_sicherung"], M["foto_backups"], M["gui_seite_sicherungen"]
tmp = tempfile.mkdtemp()
bilder, sich = os.path.join(tmp, "Bilder"), os.path.join(tmp, "Sicherung")
os.makedirs(bilder)


def datei(p, inhalt):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(inhalt)


def lies(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def lauf(kennung, name, **zusatz):
    """Wie „Fotiqueta Albums“ einen Lauf anlegt (sicherung.py, Klasse Lauf)."""
    foto = os.path.join(bilder, name)
    datei(foto, "nachher")
    ordner = os.path.join(sich, SI.LAEUFE_ORDNER, kennung)
    z = SI.sicherungs_ziel(foto, ordner)
    datei(z, "vorher")
    kopf = {"id": kennung, "start": "2026-12-18 10:00:00", "ende": "2026-12-18 10:00:05", "bild_ordner": bilder,
            "modell": SI.ART_ALBUMS, "art": SI.ART_ALBUMS, "version": "26.12.18", "vorgang": "Nextcloud → Fotos",
            "zurueckgenommen": None, "anzahl": 1, **zusatz}
    datei(os.path.join(ordner, "lauf.json"), json.dumps(kopf, ensure_ascii=False, indent=1))
    datei(os.path.join(ordner, "lauf.jsonl"), "\n" + json.dumps({
        "original": foto, "sicherung": os.path.relpath(z, ordner), "protokoll": None, "schluessel": None, "ki_vorher": None,
        "ohne_protokoll": True}, ensure_ascii=False) + "\n")
    return foto, ordner


ANGABEN = {"alt": "Süd", "neu": "Nord", "dateien": [os.path.join(bilder, "_Fotiqueta_Ordner.json")]}
NEXTCLOUD = {"alt": "Süd", "neu": "Nord", "konto": "0123456789abcdef"}

print("1) Erkennen")
check("Umbenennen mit Ordner-Angaben", fb.nur_dort_zuruecknehmen({"art": SI.ART_ALBUMS, "angaben": ANGABEN}) == "Fotiqueta Albums")
check("Umbenennen in Nextcloud", fb.nur_dort_zuruecknehmen({"art": SI.ART_ALBUMS, "nextcloud": NEXTCLOUD}) == "Fotiqueta Albums")
check("unbekanntes Programm: sein Name", fb.nur_dort_zuruecknehmen({"art": "Anderes", "nextcloud": NEXTCLOUD}) == "Anderes")
check("ohne Art: Fotiqueta Albums", fb.nur_dort_zuruecknehmen({"angaben": ANGABEN}) == "Fotiqueta Albums")
for kopf in ({"art": SI.ART_ALBUMS}, {"art": SI.ART_ALBUMS, "angaben": {}}, {"art": SI.ART_ALBUMS, "angaben": "x"},
             {"art": SI.ART_TAGEDITOR}, {"art": SI.ART_ALBUMS, "nextcloud": None}):
    check(f"kein Umbenennen: {kopf}", fb.nur_dort_zuruecknehmen(kopf) is None)

print("2) Zurücknehmen in Fotiqueta")
for nr, (zusatz, sperrt) in enumerate((({"angaben": ANGABEN}, True), ({"nextcloud": NEXTCLOUD}, True),
                                        ({"angaben": ANGABEN, "nextcloud": NEXTCLOUD}, True), ({}, False))):
    kennung = f"2026-12-18_10-00-0{nr}"
    foto, ordner = lauf(kennung, f"f{nr}.jpg", **zusatz)
    vorher = lies(os.path.join(ordner, "lauf.json"))
    aus = io.StringIO()
    with contextlib.redirect_stdout(aus):
        r = fb.laeufe_zuruecknehmen(sich, [kennung], bilder)
    if sperrt:
        check(f"{sorted(zusatz)}: abgelehnt, Foto und Lauf unverändert", r == (0, 1, 0) and lies(foto) == "nachher"
              and lies(os.path.join(ordner, "lauf.json")) == vorher and fb.LETZTE_FEHLER.get("laeufe") == 1, (r, fb.LETZTE_FEHLER))
        check("... die Meldung nennt das Programm", "Fotiqueta Albums" in aus.getvalue(), aus.getvalue())
    else:
        check("ohne Umbenennen: wie bisher zurückgenommen", r == (1, 0, 1) and lies(foto) == "vorher", r)
check("nur_dort_laeufe: genau die drei mit Umbenennen",
      sorted(fb.nur_dort_laeufe(sich)) == [f"2026-12-18_10-00-0{n}" for n in range(3)], fb.nur_dort_laeufe(sich))

print("3) Seite „Sicherungen“")
check("Art „Fotiqueta Albums“ angezeigt", GS.art_text(SI.ART_ALBUMS) == "Fotiqueta Albums", GS.art_text(SI.ART_ALBUMS))
warnungen, fragen = [], []
GS.messagebox.showwarning = lambda *a, **k: warnungen.append(a[1])


class Seite:
    lauf = types.SimpleNamespace(laeuft=lambda: False)

    def __init__(self, laeufe=(), backups=()):
        self.l, self.b = list(laeufe), list(backups)

    def _markierte_laeufe(self):
        return self.l

    def _markierte_backups(self):
        return self.b

    def _sicherungs_ordner(self):
        return sich

    def _ordner(self):
        return bilder

    def _sich_frage(self, text, *a, **k):
        fragen.append((text, a))
        return False


alle = {l["id"]: l for l in fb.laeufe(sich, bilder)}
GS.SeiteSicherungen.laeufe_rueckgaengig(Seite([alle["2026-12-18_10-00-00"], alle["2026-12-18_10-00-01"]]))
check("Umbenennen markiert: Hinweis statt Rückfrage", len(warnungen) == 1 and not fragen and "Fotiqueta Albums" in warnungen[0]
      and warnungen[0].count("Fotiqueta Albums  (") == 2, (warnungen, fragen))
warnungen.clear()
GS.SeiteSicherungen.laeufe_rueckgaengig(Seite([dict(alle["2026-12-18_10-00-00"], zurueckgenommen=None)]))
check("ein Lauf: Einzahl", warnungen and warnungen[0].startswith(GS._si_text("nur_dort", anzahl=1, programm="X", liste="")[:12]), warnungen)
warnungen.clear()
neu = fb.laeufe(sich, bilder)
GS.SeiteSicherungen.laeufe_rueckgaengig(Seite([{"id": "x", "zurueckgenommen": None, "anzahl": 1, "bilder": []}]))
check("Lauf ohne Kopf (wie in älteren Tests): keine Sperre, es geht zur Rückfrage", not warnungen and len(fragen) == 1, (warnungen, fragen))
fragen.clear()
eintraege = [e for e in fb.liste(sich, bilder) if e["lauf"] == "2026-12-18_10-00-01"]
GS.SeiteSicherungen.backups_wiederherstellen(Seite(backups=eintraege))
check("Einzelnes Foto aus dem Umbenennen: Rückfrage mit gelbem Hinweis", len(fragen) == 1 and "Fotiqueta Albums" in fragen[0][0]
      and fragen[0][1][1] == ("ansehen", "ansehen", "klein"), fragen)
fragen.clear()
GS.SeiteSicherungen.backups_wiederherstellen(Seite(backups=[e for e in fb.liste(sich, bilder) if e["lauf"] == "2026-12-18_10-00-03"]))
check("... ohne Umbenennen: Rückfrage wie bisher", len(fragen) == 1 and "Fotiqueta Albums" not in fragen[0][0]
      and fragen[0][1][1] == ("ansehen", "klein"), fragen)

print("4) Texte in allen Sprachen")
for l in ("de", "en", "es"):
    with open(os.path.join(paket, "sprachen", l, "seite_sicherungen.json"), encoding="utf-8-sig") as f:
        s = json.load(f)
    with open(os.path.join(paket, "sprachen", l, "foto_backups.json"), encoding="utf-8-sig") as f:
        b = json.load(f)
    check(f"{l}: Texte da, Platzhalter vollständig", s["arten"]["albums"] == "Fotiqueta Albums"
          and all("{programm}" in t and "{liste}" in t for t in s["nur_dort"].values())
          and "{programm}" in s["nur_dort_hinweis"] and s["nur_dort_hinweis"].startswith("\n\n")
          and "{programm}" in b["nur_dort"] and "{zeit}" in b["nur_dort"])

try:
    root.destroy()
except tk.TclError:
    pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
