# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 481 (Nutzer 19.12.2026: „wieder ‚ewiges‘ gleich fertig“): „Ordner prüfen“, Teil 2 (doppelte Fotos/Videos)
# schätzt die Restzeit nach gelesenen Bytes statt nach der Anzahl - 700 kleine Fotos sagten „gleich fertig“, obwohl
# noch große Videos kamen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, shutil, tempfile, importlib.util

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_pruefung as P
import ft_zahlen

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

h = tempfile.mkdtemp()
try:
    pfade = []
    for i in range(10):                                   # zehn kleine gleiche Paare
        for n in ("a", "b"):
            p = os.path.join(h, f"klein_{i}_{n}.mp4")
            open(p, "wb").write(bytes([i + 1]) * 100)
            pfade.append(p)
    for n in ("a", "b"):                                  # ein großes Paar
        p = os.path.join(h, f"gross_{n}.mp4")
        open(p, "wb").write(b"G" * 200000)
        pfade.append(p)
    stand = []
    gleich, _ = P.doppelte_finden(pfade, fortschritt=lambda n, g, bf, bg: stand.append((n, g, bf, bg)))
    check("11 Duplikate gefunden", len(gleich) == 11, len(gleich))
    check("Fortschritt mit Bytes: am Ende alles gelesen", stand[-1] == (22, 22, 402000, 402000), stand[-1])
    check("Bytes steigen mit jeder Datei", all(b[2] > a[2] for a, b in zip(stand, stand[1:])))

    print("Restzeit: nach Bytes statt nach Anzahl")
    # 20 von 22 Dateien fertig, aber erst 2.000 von 402.000 Bytes - nach Anzahl „gleich fertig“, nach Bytes noch lange
    nach_anzahl = ft_zahlen.Restzeit().schaetze(60, 20, 22)
    nach_bytes = ft_zahlen.Restzeit().schaetze(60, 2000, 402000)
    check("nach Anzahl wenige Sekunden", nach_anzahl < 10, nach_anzahl)
    check("nach Bytes viele Minuten", nach_bytes > 600, nach_bytes)
    quelle = open(os.path.join(paket, "ft_pruefung.py"), encoding="utf-8").read()
    check("„Ordner prüfen“ reicht die Bytes an die Restzeit weiter",
          'lambda n, g, bf, bg: stand("doppelte", n, g, bf, bg)' in quelle
          and "fertig, alle = (b_fertig, b_gesamt) if b_gesamt else (nr, gesamt)" in quelle)
finally:
    shutil.rmtree(h, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
