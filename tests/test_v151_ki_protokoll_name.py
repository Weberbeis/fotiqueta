# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 562: das KI-Protokoll heißt mit „_“ vorne; Dateien mit altem Namen gelten weiter und werden ohne Verlust umbenannt.
import os, sys, json, tempfile, shutil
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


import Fotiqueta_kern as ft
M = sys.modules
E, FP, Z, TE, G = (M[n] for n in ("ft_einstellungen", "ft_protokoll", "ft_zahlen", "ft_tageditor", "ft_gesichter"))
import dateinamen_bereinigen as db
import foto_backups as fb
J = os.path.join
NEU, ALT, WEG = "_Fotiqueta_KI_Tags.json", "Fotiqueta_KI_Tags.json", "_Fotiqueta_KI_Tags_alt.json"
temp = tempfile.mkdtemp()


def ordner(name, **dateien):
    o = J(temp, name)
    os.makedirs(o)
    for n, d in dateien.items():
        schreib(J(o, {"neu": NEU, "alt": ALT}[n]), d)
    return o


def schreib(p, d):
    with open(p, "w", encoding="utf-8") as f:
        f.write(d if isinstance(d, str) else json.dumps(d))


def journal(p, k, e):
    with open(p + ".journal", "a", encoding="utf-8") as f:
        f.write(json.dumps({"k": k, "e": e}) + "\n")


def lies(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ein(tag, zeit="2026-01-01"):
    return {"ki_tags": [tag], "zeit": zeit}


print("== Name")
check("überall derselbe neue Name", {E.KI_PROTOKOLL_DATEI, Z.KI_DATEI_NEU, db.PROTOKOLL, fb.KI_PROTOKOLL} == {NEU})
check("alter Name", Z.KI_DATEI_ALT == ALT)

print("== Umbenennen beim Lauf")
o = ordner("a", alt={"a.jpg": ein("Hund")})
journal(J(o, ALT), "b.jpg", ein("Katze"))
roh = open(J(o, ALT), "rb").read()
p = FP.protokoll_umbenennen(o)
check("neuer Name, Inhalt byte-gleich", p == J(o, NEU) and open(p, "rb").read() == roh)
check("Journal mitgenommen", sorted(os.listdir(o)) == [NEU, NEU + ".journal"], os.listdir(o))
check("beide Einträge da", set(FP.lade_ki_protokoll(p)) == {"a.jpg", "b.jpg"})
check("zweites Mal ändert nichts", FP.protokoll_umbenennen(o) == p and len(os.listdir(o)) == 2)
o = ordner("leer")
check("ohne Protokoll: neuer Pfad, nichts angelegt", FP.protokoll_umbenennen(o) == J(o, NEU) and not os.listdir(o))
o = ordner("nurjournal")
journal(J(o, ALT), "b.jpg", ein("Katze"))
check("nur ein Journal (erster Lauf abgestürzt)", set(FP.lade_ki_protokoll(FP.protokoll_umbenennen(o))) == {"b.jpg"})

print("== Beide Namen nebeneinander")
o = ordner("b", neu={"a.jpg": ein("neu", "2026-05-01"), "c.jpg": ein("alt", "2026-01-01")},
           alt={"a.jpg": ein("alt", "2026-01-01"), "c.jpg": ein("neu", "2026-05-01"), "d.jpg": ein("nur alt")})
journal(J(o, ALT), "e.jpg", ein("aus Journal"))
d = FP.lade_ki_protokoll(FP.protokoll_umbenennen(o))
check("je Foto der neuere Eintrag, keiner verloren", {k: v["ki_tags"][0] for k, v in d.items()} ==
      {"a.jpg": "neu", "c.jpg": "neu", "d.jpg": "nur alt", "e.jpg": "aus Journal"}, d)
check("alte Datei bleibt als _alt", sorted(os.listdir(o)) == sorted([NEU, WEG]), os.listdir(o))
o = ordner("kaputt", neu={"a.jpg": ein("x")}, alt="{kaputt")
FP.protokoll_umbenennen(o)
check("unlesbare alte Datei: nichts angefasst", sorted(os.listdir(o)) == sorted([NEU, ALT])
      and open(J(o, ALT)).read() == "{kaputt" and lies(J(o, NEU)) == {"a.jpg": ein("x")})

print("== Gesperrt (Synchronisierung)")
o = ordner("gesperrt", alt={"a.jpg": ein("Hund")})
_replace, Z.ERSETZEN_PAUSE = os.replace, 0.01


def zu(*a, **k):
    raise PermissionError(13, "gesperrt")


os.replace = zu
try:
    p = FP.protokoll_umbenennen(o)
finally:
    os.replace = _replace
check("der alte Name gilt weiter", p == J(o, ALT) and os.listdir(o) == [ALT], (p, os.listdir(o)))

print("== Suche in Ober- und Unterordnern")
o = ordner("suche", alt={os.path.normcase(J("u", "a.jpg")): ein("oben")})
os.makedirs(J(o, "u", "v"))
schreib(J(o, "u", "v", ALT), {"b.jpg": ein("unten")})
foto = J(o, "u", "a.jpg")
schreib(foto, "x")
for name, f in (("Tag-Editor", TE.editor_protokoll_fuer), ("Gesichter", G._protokoll_fuer)):
    p, s, e = f(foto)
    check(name + " findet den alten Namen", p == J(o, ALT) and e == ein("oben"), (p, s, e))
merker = {J(o, "u", NEU): {"a.jpg": ein("eben angelegt")}}
check("Tag-Editor: eben angelegtes Protokoll nur im Merker", TE.editor_protokoll_fuer(foto, merker)[2] == ein("eben angelegt"))
_bo = E.BILD_ORDNER
E.BILD_ORDNER = J(o, "u")
try:
    prot = {}
    n = FP.lade_weitere_protokolle(prot, J(o, "u", NEU))
finally:
    E.BILD_ORDNER = _bo
check("Lauf liest beide mit", n == 2 and set(prot) == {"a.jpg", os.path.normcase(J("v", "b.jpg"))}, prot)

print("== Dateinamen bereinigen")
o = ordner("plan", alt={"a b.jpg": ein("Hund")})
os.makedirs(J(o, "sub"))
schreib(J(o, "sub", ALT), {})
schreib(J(o, "sub", ALT + ".journal"), "")
os.makedirs(J(o, "beide"))
schreib(J(o, "beide", ALT), {})
schreib(J(o, "beide", NEU), {})
alt_v = db.BERICHTE_VORANSTELLEN
db.BERICHTE_VORANSTELLEN = True
zeilen, konflikte = db.plane(o)[:2]
treffer = [z for z in zeilen if z["Alt"] == ALT]
check("im Plan, wo es geht", [(z["Ordner"], z["Neu"]) for z in treffer] == [(o, NEU)], treffer)
check("beide vorhanden: nur gemeldet", [k["Ordner"] for k in konflikte if k["Datei"] == ALT] == [J(o, "beide")], konflikte)
db.BERICHTE_VORANSTELLEN = False
check("Häkchen aus: nicht im Plan", not [z for z in db.plane(o)[0] if z["Alt"] == ALT])
db.BERICHTE_VORANSTELLEN = alt_v
os.rename(J(o, "a b.jpg"), J(o, "a_b.jpg")) if os.path.exists(J(o, "a b.jpg")) else schreib(J(o, "a_b.jpg"), "x")
os.rename(J(o, ALT), J(o, NEU))
n = db.stelle_protokolle_um([{"Ordner": o, "Alt": ALT, "Neu": NEU}, {"Ordner": o, "Alt": "a b.jpg", "Neu": "a_b.jpg"}], o, J(temp, "sich"))
check("Einträge folgen im selben Durchgang", n == 1 and set(lies(J(o, NEU))) == {"a_b.jpg"}, lies(J(o, NEU)))
o = ordner("zweige", alt={"a b.jpg": ein("Hund")})
n = db.stelle_protokolle_um([{"Ordner": o, "Alt": "a b.jpg", "Neu": "a_b.jpg"}], o, J(temp, "sich2"))
check("auch mit altem Namen", n == 1 and set(lies(J(o, ALT))) == {"a_b.jpg"} and not os.path.exists(J(o, NEU)))
schreib(J(o, ALT + ".journal"), "")
check("Journal unter altem Namen wird bemerkt", db._journal_darueber({o}) and db._protokolle_oberhalb(o) is None)

import gui_texte
o = ordner("zahlen", alt={"a b.jpg": ein("Hund")})
schreib(J(o, "a b.jpg"), "x"); schreib(J(o, "c d.jpg"), "x")
check("Schritt 564: Tipp zählt getaggte Fotos auch mit altem Namen richtig", gui_texte.bereinigen_zahlen(o) == (1, 1), gui_texte.bereinigen_zahlen(o))

print("== Sicherungen von vor der Umbenennung")
o = ordner("rueck", neu={"a.jpg": ein("nachher")})
eintrag = {"original": J(o, "a.jpg"), "protokoll": J(o, ALT), "schluessel": "a.jpg", "ki_vorher": ein("vorher")}
check("alter Name in der Sicherung ist gültig", fb._protokoll_gueltig(eintrag))
check("neuer auch", fb._protokoll_gueltig(dict(eintrag, protokoll=J(o, NEU))))
check("fremder Name nicht", not fb._protokoll_gueltig(dict(eintrag, protokoll=J(o, "x_" + ALT))))
erg = fb._setze_ki_protokoll([(J(o, ALT), "a.jpg", ein("vorher"))])
check("Rückgängig schreibt in die umbenannte Datei", erg == (1, []) and lies(J(o, NEU)) == {"a.jpg": ein("vorher")}
      and not os.path.exists(J(o, ALT)), (erg, os.listdir(o)))
o = ordner("rueck2", alt={"a.jpg": ein("nachher")})
fb._setze_ki_protokoll([(J(o, NEU), "a.jpg", None)])
check("und umgekehrt", lies(J(o, ALT)) == {} and os.listdir(o) == [ALT], os.listdir(o))

shutil.rmtree(temp, ignore_errors=True)
print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
