# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 453 (Nutzer 17.12.2026): Im Sicherungsordner liegen auch Läufe von „Nextcloud-Alben“. Format und Ordneraufbau bleiben, ihre
# zusätzlichen Angaben („vorgang“, „ohne_protokoll“, weitere) überstehen das Zurücknehmen; gesperrte Dateien richten nichts an.
# Schritt 456: Läufe mit Umbenennen („angaben“/„nextcloud“) nimmt Fotiqueta nicht mehr zurück (test_v111) - hier ein Lauf ohne.
import os, sys, json, tempfile, builtins
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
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
SI, E = M["ft_sicherung"], M["ft_einstellungen"]
import foto_backups as fb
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


protokoll = os.path.join(bilder, fb.KI_PROTOKOLL)


def fremder_lauf(kennung, name):
    """Wie „Nextcloud-Alben“ ihn anlegt (sicherung.py, Klasse Lauf)."""
    foto = os.path.join(bilder, name)
    datei(foto, "nachher")
    ordner = os.path.join(sich, SI.LAEUFE_ORDNER, kennung)
    z = SI.sicherungs_ziel(foto, ordner)
    datei(z, "vorher")
    kopf = {"id": kennung, "start": "2026-12-17 21:00:00", "ende": "2026-12-17 21:00:05", "bild_ordner": bilder,
            "modell": "Nextcloud-Alben", "art": "Nextcloud-Alben", "version": "1", "vorgang": "Nextcloud → Fotos",
            "zurueckgenommen": None, "eigene_angabe": {"alt": "Süd", "neu": "Nord", "liste": [1, 2]}, "anzahl": 1}
    datei(os.path.join(ordner, "lauf.json"), json.dumps(kopf, ensure_ascii=False, indent=1))
    datei(os.path.join(ordner, "lauf.jsonl"), "\n" + json.dumps({
        "original": foto, "sicherung": os.path.relpath(z, ordner), "protokoll": None, "schluessel": None, "ki_vorher": None,
        "ohne_protokoll": True}, ensure_ascii=False) + "\n")
    return foto, ordner, kopf


print("1) Anzeigen und zurücknehmen")
foto, ordner, kopf = fremder_lauf("2026-12-17_21-00-00", "a.jpg")
datei(protokoll, json.dumps({"a.jpg": {"subject": ["Baum"]}}))
zeilen = lies(os.path.join(ordner, "lauf.jsonl"))
l = fb.laeufe(sich)
check("erscheint mit Art „Nextcloud-Alben“", len(l) == 1 and l[0]["art"] == "Nextcloud-Alben" and l[0]["anzahl"] == 1, l)
r = fb.laeufe_zuruecknehmen(sich, ["2026-12-17_21-00-00"], bilder)
neu = json.loads(lies(os.path.join(ordner, "lauf.json")))
check("Foto zurück, Lauf vermerkt", r == (1, 0, 1) and lies(foto) == "vorher" and bool(neu["zurueckgenommen"]), r)
check("alle übrigen Angaben im Kopf unverändert (auch „vorgang“ und eigene Angaben)",
      {k: v for k, v in neu.items() if k != "zurueckgenommen"} == {k: v for k, v in kopf.items() if k != "zurueckgenommen"}, neu)
check("lauf.jsonl unberührt", lies(os.path.join(ordner, "lauf.jsonl")) == zeilen)
check("KI-Protokoll unberührt („ohne_protokoll“)", json.loads(lies(protokoll)) == {"a.jpg": {"subject": ["Baum"]}}, lies(protokoll))

print("2) Gesperrte Dateien")
echt = builtins.open
for nr, gesperrt in enumerate(("lauf.json", "lauf.jsonl")):
    kennung = f"2026-12-17_22-00-0{nr}"
    foto, ordner, kopf = fremder_lauf(kennung, f"b{nr}.jpg")
    vorher = lies(os.path.join(ordner, "lauf.json"))

    def zu(p, *a, **k):
        if isinstance(p, str) and os.path.basename(p) == gesperrt and os.path.basename(os.path.dirname(p)) == kennung:
            raise PermissionError(13, "gesperrt", p)
        return echt(p, *a, **k)
    builtins.open = zu
    try:
        r = fb.laeufe_zuruecknehmen(sich, [kennung], bilder)
    finally:
        builtins.open = echt
    check(f"{gesperrt} gesperrt: als Fehler gemeldet, nichts verändert", r == (0, 1, 0) and lies(foto) == "nachher"
          and lies(os.path.join(ordner, "lauf.json")) == vorher, (r, lies(os.path.join(ordner, "lauf.json"))[:80]))
    r = fb.laeufe_zuruecknehmen(sich, [kennung], bilder)
    check("... danach klappt es, Angaben noch da", r == (1, 0, 1) and lies(foto) == "vorher"
          and json.loads(lies(os.path.join(ordner, "lauf.json")))["eigene_angabe"] == kopf["eigene_angabe"], r)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
