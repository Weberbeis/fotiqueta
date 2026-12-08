# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 277 (nach externer Code-Analyse: „Wo lebt dieser Name eigentlich?“): die Regel „jeder Name steht in genau
# EINEM Modul“ wird geprüft statt nur beachtet - sonst reicht die Fassade (ft.NAME / gui.NAME) beim Lesen nur das erste
# Modul weiter und setzt beim Schreiben ALLE Module mit diesem Namen. Dazu: jedes Modul ist in der Modulliste der
# Fassade und in der Vorabprüfung von EXE_erstellen.bat eingetragen. Liest nur Quelltext (Syntaxbaum), lädt nichts.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import os, re, ast, glob, collections

paket = os.path.dirname(os.path.abspath(SKRIPT))

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def quelle(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


def namen(datei):
    """Auf Modulebene definierte Namen (Funktionen, Klassen, Zuweisungen) - ohne Importe und __dunder__."""
    aus = []
    for n in ast.parse(quelle(datei)).body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            aus.append(n.name)
        elif isinstance(n, ast.Assign):
            for z in n.targets:
                aus += [e.id for e in ast.walk(z) if isinstance(e, ast.Name)]
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            aus.append(n.target.id)
    return {x for x in aus if not x.startswith("__")}


def tupel(datei, name):
    """Inhalt eines Tupels auf Modulebene als Liste von Texten (Zeichenketten oder Namen)."""
    for n in ast.parse(quelle(datei)).body:
        if isinstance(n, ast.Assign) and any(isinstance(z, ast.Name) and z.id == name for z in n.targets):
            return [e.value if isinstance(e, ast.Constant) else e.id for e in n.value.elts]
    return None


def doppelte(module):
    wo = collections.defaultdict(list)
    for m in module:
        for x in namen(m + ".py"):
            wo[x].append(m)
    return {x: ms for x, ms in wo.items() if len(ms) > 1}


bat = quelle("EXE_erstellen.bat")


def bat_liste(praefix):
    m = re.search(r"for %%m in \(([^)]*)\) do if not exist \"" + praefix + r"%%m\.py\"", bat)
    return m.group(1).split() if m else None


print("1) Oberfläche: jeder Name in genau einem gui-Modul")
gui_dateien = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(paket, "gui_*.py")))
check("gui-Module gefunden", len(gui_dateien) >= 15, gui_dateien)
gui_liste = tupel("Fotiqueta.py", "_MODULNAMEN") or []
check("Fotiqueta.py: jedes gui-Modul steht in _MODULNAMEN", sorted(gui_liste) == gui_dateien,
      (sorted(set(gui_dateien) - set(gui_liste)), sorted(set(gui_liste) - set(gui_dateien))))
check("Fotiqueta.py: _MODULE nennt dieselben Module", tupel("Fotiqueta.py", "_MODULE") == gui_liste,
      tupel("Fotiqueta.py", "_MODULE"))
bg = bat_liste("gui_") or []
check("EXE_erstellen.bat prüft jedes gui-Modul (Zeile mit gui_%%m)", sorted("gui_" + m for m in bg) == gui_dateien,
      sorted(set(gui_dateien) - {"gui_" + m for m in bg}))
d = doppelte(gui_dateien + ["Fotiqueta"])
check("Kein Name in zwei gui-Modulen (oder zusätzlich in der Startdatei)", not d, d)

print("2) Kern: jeder Name in genau einem Modul der Fassade")
ft_dateien = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(paket, "ft_*.py")))
check("ft-Module gefunden", len(ft_dateien) >= 15, ft_dateien)
ft_liste = tupel("Fotiqueta_kern.py", "_MODULNAMEN") or []
check("Fotiqueta_kern.py: jedes ft-Modul steht in _MODULNAMEN", sorted(ft_liste) == ft_dateien,
      (sorted(set(ft_dateien) - set(ft_liste)), sorted(set(ft_liste) - set(ft_dateien))))
bf = bat_liste("ft_") or []
check("EXE_erstellen.bat prüft jedes ft-Modul (Zeile mit ft_%%m)", sorted("ft_" + m for m in bf) == ft_dateien,
      sorted(set(ft_dateien) - {"ft_" + m for m in bf}))
# _MODULE des Kerns: die Module, an die ft.NAME weitergereicht wird (ft_einstellungen heißt dort E). Bewusst NICHT
# darin: ft_tiere (spiegelt die Namen von ft_gesichter), ft_sprache, ft_ausgabe, ft_inhalt, ft_nacharbeiten.
fassade = [{"E": "ft_einstellungen"}.get(m, m) for m in (tupel("Fotiqueta_kern.py", "_MODULE") or [])]
check("Kern-Fassade gelesen", "ft_einstellungen" in fassade and "ft_tags" in fassade, fassade)
check("ft_tiere bewusst nicht in der Fassade", "ft_tiere" not in fassade)
# Bekannte Doppelungen (Stand Schritt 277; Schritt 283: geschuetzte_tags/zusammenfassung umbenannt) - heute harmlos, weil das Programm sie immer mit Modulnamen aufruft
# (z. B. ft_exiftool._mt_text); über die Fassade erreichbar ist aber nur das erste
# Modul, und gui/ft.NAME = ... setzte alle. Nicht erweitern - neue Namen eindeutig wählen; beim nächsten Anfassen
# eines dieser Module umbenennen und hier streichen.
BEKANNT = {
    "_mt_text": {"ft_exiftool", "ft_sicherung", "ft_protokoll", "ft_ki"},   # Texthelfer für meldungen.json
    "_stand": {"ft_sicherung", "ft_bibliotheken"},
    "_GUID": {"ft_rechtschreibung", "ft_verknuepfung"},          # COM-Hilfen (Windows-Wörterbuch / Verknüpfung)
    "_guid": {"ft_rechtschreibung", "ft_verknuepfung"},
    "_methode": {"ft_rechtschreibung", "ft_verknuepfung"},
    "_freigeben": {"ft_rechtschreibung", "ft_verknuepfung"},
}
d = doppelte(fassade + ["Fotiqueta_kern"])
neu = {x: ms for x, ms in d.items() if set(ms) != BEKANNT.get(x)}
check("Kein NEUER Name in zwei Modulen der Kern-Fassade (oder zusätzlich im Kern)", not neu, neu)
erledigt = sorted(set(BEKANNT) - set(d))
check("Liste der bekannten Doppelungen ist aktuell (Umbenanntes dort streichen)", not erledigt, erledigt)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
import sys
sys.exit(1 if fail else 0)
