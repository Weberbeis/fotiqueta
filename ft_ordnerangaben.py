"""Fotiqueta: Ordner-Angaben - feste Tags und bekannter Ort je Ordner (Schritt 114).

Nutzeridee (24.11.2026): „Kann man Tags mitgeben, die geschrieben werden müssen? Oder Ortsnamen, wenn diese ohnehin
bekannt sind? … Ich weiß doch, wo das war.“ Anlass: Fotos ohne GPS und eine KI, die einen Wels als „Karpfen“ sah.

Die Angaben liegen als kleine Datei `_Fotiqueta_Ordner.json` im Ordner und gelten für ihn und alle Unterordner -
auch bei späteren Läufen. Je Feld gewinnt die nächstgelegene Angabe (ein Unterordner kann also nur den Ort oder nur
die Tags anders setzen). Feste Tags kommen in jedes Foto und zählen als EIGENE Tags (nicht ins KI-Protokoll); der Ort
gilt nur für Fotos ohne GPS. Beides geht zusätzlich als Hinweis an die KI.

Teil des Kerns - Einstellungen als E.NAME, keine Importe des Kerns. Namen sind bewusst eindeutig (Kern-Fassade)."""
import json
import os
import ft_zahlen                      # Schritt 268: ersetze_sicher

ORDNER_ANGABEN_DATEI = "_Fotiqueta_Ordner.json"
ORDNER_ANGABEN_FELDER = ("ort", "bundesland", "land")
_angaben_cache = {}


def ordner_angaben_cache_leeren():
    """Zu Beginn jedes Laufs (und nach dem Speichern) - die Dateien können sich geändert haben."""
    _angaben_cache.clear()


def _saubere_tags(tags):
    if isinstance(tags, str):
        tags = tags.split(",")
    if not isinstance(tags, (list, tuple)):            # Schritt 257: Zahl/Objekt aus einer beschädigten Datei
        tags = []
    erg = []
    for t in tags or []:
        # Schritt 258: nur Texte (keine Listen/None als „Tag“). Schritt 259 (Code-Prüfung): eine Zahl (von Hand
        # eingetragen, z. B. 2024 ohne Anführungszeichen) gilt als Text, statt still wegzufallen
        if isinstance(t, int) and not isinstance(t, bool) and abs(t) < 10 ** 15:
            t = str(t)
        elif isinstance(t, float) and t == t and abs(t) < 1e15:
            t = str(int(t)) if t.is_integer() else str(t)
        elif not isinstance(t, str):
            continue
        t = " ".join(t.split())
        if t and t.lower() not in {x.lower() for x in erg}:
            erg.append(t)
    return erg


def ordner_angaben_lesen(ordner):
    """Nur die Angaben dieses einen Ordners: {"tags": [...], "ort", "bundesland", "land"} (leer, wenn keine Datei)."""
    leer = {"tags": [], "ort": "", "bundesland": "", "land": ""}
    pfad = os.path.join(ordner, ORDNER_ANGABEN_DATEI)
    if not os.path.isfile(pfad):
        return leer
    try:
        with open(pfad, encoding="utf-8-sig") as f:
            d = json.load(f)
    except (OSError, ValueError, RecursionError):
        return leer
    if not isinstance(d, dict):                        # Schritt 257: beschädigt/fremd - wie keine Angaben
        return leer
    erg = {"tags": _saubere_tags(d.get("tags"))}
    for k in ORDNER_ANGABEN_FELDER:
        v = d.get(k)
        erg[k] = " ".join(v.split()) if isinstance(v, str) else ""
    return erg


def _sichere_defekte_datei(pfad):
    """Schritt 258 (Code-Prüfung): eine vorhandene, aber unlesbare Datei (beschädigt, fremd, von Hand verändert) wird vor
    dem Überschreiben/Entfernen umbenannt („….json.defekt“, bei Bedarf mit Nummer) - der Dialog zeigte sie als leer an,
    das Speichern hätte ihren Inhalt sonst ohne Spur ersetzt. Gibt den neuen Namen oder None zurück."""
    if not os.path.isfile(pfad):
        return None
    try:
        with open(pfad, encoding="utf-8-sig") as f:
            if isinstance(json.load(f), dict):
                return None
    except OSError:                                    # gesperrt o. Ä.: kein Befund über den Inhalt
        return None
    except (ValueError, RecursionError):
        pass
    ziel, nr = pfad + ".defekt", 1
    while os.path.exists(ziel):
        nr += 1
        ziel = f"{pfad}.defekt{nr}"
    try:
        os.replace(pfad, ziel)
        return ziel
    except OSError:
        return None


def ordner_angaben_speichern(ordner, tags, ort="", bundesland="", land=""):
    """Schreibt die Angaben (atomar). Alles leer -> Datei wird entfernt. Gibt den Dateipfad zurück (oder None)."""
    pfad = os.path.join(ordner, ORDNER_ANGABEN_DATEI)
    daten = {"version": 1, "tags": _saubere_tags(tags), "ort": " ".join(str(ort).split()),
             "bundesland": " ".join(str(bundesland).split()), "land": " ".join(str(land).split())}
    ordner_angaben_cache_leeren()
    _sichere_defekte_datei(pfad)
    if not daten["tags"] and not any(daten[k] for k in ORDNER_ANGABEN_FELDER):
        if os.path.isfile(pfad):
            os.remove(pfad)
        return None
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    ft_zahlen.ersetze_sicher(tmp, pfad)       # Schritt 268: OneDrive hält kurz fest
    return pfad


def ordner_angaben_fuer_foto(pfad):
    """Wirksame Angaben für ein Foto: vom Ordner des Fotos nach oben; je Feld gewinnt die nächste Angabe.
    {"tags": [...], "ort", "bundesland", "land", "quelle_tags", "quelle_ort"} (quelle = Ordner der Angabe)."""
    ordner = os.path.dirname(os.path.abspath(pfad))
    if ordner in _angaben_cache:
        return _angaben_cache[ordner]
    erg = {"tags": [], "ort": "", "bundesland": "", "land": "", "quelle_tags": "", "quelle_ort": ""}
    o = ordner
    while True:
        a = ordner_angaben_lesen(o)
        if a["tags"] and not erg["quelle_tags"]:
            erg["tags"], erg["quelle_tags"] = a["tags"], o
        if any(a[k] for k in ORDNER_ANGABEN_FELDER) and not erg["quelle_ort"]:
            for k in ORDNER_ANGABEN_FELDER:
                erg[k] = a[k]
            erg["quelle_ort"] = o
        oben = os.path.dirname(o)
        if oben == o or (erg["quelle_tags"] and erg["quelle_ort"]):
            break
        o = oben
    _angaben_cache[ordner] = erg
    return erg


def ordner_angaben_ort(angaben):
    """Ort im Format der Ortsauflösung ({"ort", "bundesland", "land"}) oder None."""
    if not angaben or not any(angaben.get(k) for k in ORDNER_ANGABEN_FELDER):
        return None
    return {k: angaben.get(k, "") for k in ORDNER_ANGABEN_FELDER}


def ordner_angaben_ort_text(angaben):
    return ", ".join(angaben[k] for k in ORDNER_ANGABEN_FELDER if angaben.get(k))


def ordner_angaben_hinweis(angaben, mit_ort=True):
    """Satz für die KI-Anfrage (leer ohne Angaben). mit_ort=False, wenn das Foto eigene GPS-Daten hat."""
    import ft_inhalt                   # Schritt 237: in der Sprache der Tags (inhalt\<kürzel>\anfrage.json)
    teile = []
    if angaben and angaben.get("tags"):
        teile.append(ft_inhalt.anfrage("ordner_angaben_tags", liste=", ".join(angaben["tags"])))
    if mit_ort and ordner_angaben_ort(angaben):
        teile.append(ft_inhalt.anfrage("ordner_angaben_ort", ort=ordner_angaben_ort_text(angaben)))
    return ("\n" + " ".join(teile)) if teile else ""


def ordner_angaben_liste(wurzel):
    """Alle Ordner-Angaben, die für einen Lauf über 'wurzel' gelten: in wurzel, darunter und darüber.
    [(ordner, angaben)] - für die Start-Rückfrage und den Dialog."""
    erg = []
    o = os.path.dirname(os.path.abspath(wurzel))
    oben = []
    while True:
        if os.path.isfile(os.path.join(o, ORDNER_ANGABEN_DATEI)):
            oben.append((o, ordner_angaben_lesen(o)))
        hoeher = os.path.dirname(o)
        if hoeher == o:
            break
        o = hoeher
    erg += list(reversed(oben))
    for w, unter, dateien in os.walk(wurzel):
        unter.sort()
        if ORDNER_ANGABEN_DATEI in dateien:
            erg.append((w, ordner_angaben_lesen(w)))
    return erg
