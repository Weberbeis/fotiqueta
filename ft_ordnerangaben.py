"""Fotiqueta: Ordner-Angaben - feste Tags und bekannter Ort je Ordner (Schritt 114).

Nutzeridee (24.11.2026): „Kann man Tags mitgeben, die geschrieben werden müssen? Oder Ortsnamen, wenn diese ohnehin
bekannt sind? … Ich weiß doch, wo das war.“ Anlass: Fotos ohne GPS und eine KI, die einen Thunfisch als „Karpfen“ sah.

Die Angaben liegen als kleine Datei `_Fotiqueta_Ordner.json` im Ordner und gelten für ihn und alle Unterordner -
auch bei späteren Läufen. Je Feld gewinnt die nächstgelegene Angabe (ein Unterordner kann also nur den Ort oder nur
die Tags anders setzen). Feste Tags kommen in jedes Foto und zählen als EIGENE Tags (nicht ins KI-Protokoll); der Ort
gilt nur für Fotos ohne GPS. Beides geht zusätzlich als Hinweis an die KI.
Schritt 329: dazu Alben („alben“) - jedes Foto im Ordner und in allen Unterordnern kommt in diese Alben (Tag „Album/Name“,
ft_alben). Anders als Tags und Ort gelten Alben von ALLEN Ebenen zusammen (Ordner „2024“: „Italien 2024“, Unterordner
„Venedig“: dazu „Venedig“). Ein aus den Angaben entferntes Album bleibt in den Fotos (Entfernen im Tag-Editor).

Teil des Kerns - Einstellungen als E.NAME, keine Importe des Kerns. Namen sind bewusst eindeutig (Kern-Fassade)."""
import json
import os
import time
import ft_zahlen                      # Schritt 268: ersetze_sicher
import ft_alben                       # Schritt 329: Album-Schlüssel (Unteralben „Venezuela/2019“)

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


ORDNER_ANGABEN_OFFEN = ("alben", "tags", "ort")     # Schritt 402: Felder, die noch in die Fotos zu schreiben sind


def _saubere_alben(alben):
    """Schritt 329: Album-Schlüssel wie Tags bereinigt - Unteralben mit „/“ („Venezuela/2019“ → „Venezuela/Venezuela
    2019“, ft_alben.album_schluessel), ohne Doppelte."""
    erg = []
    for a in _saubere_tags(alben):
        k = ft_alben.album_schluessel(a)
        if k and k.lower() not in {x.lower() for x in erg}:
            erg.append(k)
    return erg


def ordner_angaben_lesen(ordner):
    """Nur die Angaben dieses einen Ordners: {"tags": [...], "ort", "bundesland", "land"} (leer, wenn keine Datei).
    Schritt 425 (Code-Durchsicht): ist die Datei da, aber nicht lesbar (von OneDrive/Nextcloud kurz gesperrt, beschädigt),
    steht der Grund in „unlesbar“ - das ist NICHT dasselbe wie „keine Angaben“: der Lauf nahm sonst die festen Tags
    dieses Ordners aus den Fotos. Gesperrt: bis zu dreimal lesen."""
    leer = {"tags": [], "ort": "", "bundesland": "", "land": "", "alben": [], "alben_entfernt": []}
    pfad = os.path.join(ordner, ORDNER_ANGABEN_DATEI)
    if not os.path.isfile(pfad):
        return leer
    for versuch in (1, 2, 3):
        try:
            with open(pfad, encoding="utf-8-sig") as f:
                d = json.load(f)
            break
        except FileNotFoundError:                      # gerade entfernt
            return leer
        except OSError as e:
            if versuch == 3:
                return dict(leer, unlesbar=e.strerror or str(e) or type(e).__name__, gesperrt=True)
            time.sleep(0.15)
        except (ValueError, RecursionError) as e:
            return dict(leer, unlesbar=f"{type(e).__name__}: {e}"[:200])
    if not isinstance(d, dict):                        # Schritt 257: beschädigt/fremd - wie keine Angaben
        return dict(leer, unlesbar=type(d).__name__)
    erg = {"tags": _saubere_tags(d.get("tags")), "alben": _saubere_alben(d.get("alben")),
           # Schritt 369: aus den Angaben genommene Alben - Lauf und „In die Fotos schreiben …“ nehmen sie heraus
           "alben_entfernt": _saubere_alben(d.get("alben_entfernt"))}
    for k in ORDNER_ANGABEN_FELDER:
        v = d.get(k)
        erg[k] = " ".join(v.split()) if isinstance(v, str) else ""
    # Schritt 402: gespeichert, aber noch nicht in die Fotos geschrieben - welche Felder („alben“, „tags“, „ort“)
    offen = [k for k in ORDNER_ANGABEN_OFFEN if k in d["offen"]] if isinstance(d.get("offen"), list) else []
    if offen:
        erg["offen"] = offen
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


def ordner_angaben_aus_eingabe(tags, ort="", bundesland="", land="", alben=()):
    """Schritt 339: Angaben so bereinigt, wie sie gespeichert würden ({"tags", "alben", "ort", "bundesland", "land"},
    wie ordner_angaben_lesen) - auch für ordner_angaben_fuer_foto(…, ersatz=…) vor dem Speichern."""
    return {"tags": _saubere_tags(tags), "ort": " ".join(str(ort or "").split()),
            "bundesland": " ".join(str(bundesland or "").split()), "land": " ".join(str(land or "").split()),
            "alben": _saubere_alben(alben)}


def ordner_angaben_speichern(ordner, tags, ort="", bundesland="", land="", alben=None, entfernt=None,
                             offen=None):
    """Schreibt die Angaben (atomar). Alles leer -> Datei wird entfernt. Gibt den Dateipfad zurück (oder None).
    alben=None: die gespeicherten Alben bleiben (Aufrufer ohne Album-Feld).
    Schritt 369 (Nutzer 13.12.2026: Album aus den Ordner-Angaben gelöscht, nicht in die Fotos geschrieben, Lauf -
    „So funktioniert es nicht.“): ein herausgenommenes Album wird als „alben_entfernt“ gemerkt (die Datei bleibt dafür
    bestehen), bis es aus den Fotos genommen ist; trägt man es wieder ein, fällt es aus der Liste.
    entfernt=None: so weiterführen; eine Liste setzt sie (leer = erledigt).
    Schritt 402 (Nutzer 16.12.2026: „ich möchte … sehen, dass hier noch Änderungen ‚offen‘ sind“): offen = Felder, in denen
    etwas dazukam, das noch nicht in den Fotos steht; None = aus dem Vergleich mit der Datei, eine Liste setzt es."""
    pfad = os.path.join(ordner, ORDNER_ANGABEN_DATEI)
    alt = ordner_angaben_lesen(ordner)
    if alt.get("gesperrt"):                    # Schritt 454: nicht über eine Datei schreiben, deren Inhalt wir nicht kennen
        raise OSError(alt["unlesbar"])
    vom_nutzer = offen is None
    if alben is None:
        alben = alt["alben"]
    daten = dict(ordner_angaben_aus_eingabe(tags, ort, bundesland, land, alben), version=1)
    neu_klein = {k.lower() for k in daten["alben"]}
    if entfernt is None:
        entfernt = alt["alben_entfernt"] + [k for k in alt["alben"] if k.lower() not in neu_klein]
    daten["alben_entfernt"] = [k for k in _saubere_alben(entfernt) if k.lower() not in neu_klein]
    if not daten["alben_entfernt"]:
        del daten["alben_entfernt"]
    if offen is None:
        offen = alt.get("offen", []) + [k for k in ("alben", "tags") if {x.lower() for x in daten[k]}
                                        - {x.lower() for x in alt[k]}]
        if any(daten[k] and daten[k] != alt[k] for k in ORDNER_ANGABEN_FELDER):
            offen.append("ort")
    offen = [k for k in ORDNER_ANGABEN_OFFEN if k in offen                  # nur, was es noch gibt
             and (any(daten[f] for f in ORDNER_ANGABEN_FELDER) if k == "ort" else daten[k])]
    if offen:
        daten["offen"] = offen
    ordner_angaben_cache_leeren()
    _sichere_defekte_datei(pfad)
    if not daten["tags"] and not daten["alben"] and not any(daten[k] for k in ORDNER_ANGABEN_FELDER) \
            and not daten.get("alben_entfernt"):
        if os.path.isfile(pfad):
            os.remove(pfad)
        pfad = None
    else:
        tmp = pfad + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=1)
        ft_zahlen.ersetze_sicher(tmp, pfad)       # Schritt 268: OneDrive hält kurz fest
    if vom_nutzer:
        _geerbtes_offen_merken(ordner, (["tags"] if alt["tags"] and not daten["tags"] else [])
                               + (["ort"] if ordner_angaben_ort(alt) and not ordner_angaben_ort(daten) else []))
    return pfad


def _geerbtes_offen_merken(ordner, felder):
    """Schritt 425 (Zufallstest): hat ein Ordner keine eigenen festen Tags bzw. keinen eigenen Ort mehr, gelten dort
    wieder die des nächsten Oberordners - in diesen Fotos stehen sie noch nicht, also dort als offen merken (gelbes „!“)."""
    for feld in felder:
        o = os.path.dirname(os.path.abspath(ordner))
        while True:
            a = ordner_angaben_lesen(o)
            if a["tags"] if feld == "tags" else ordner_angaben_ort(a):
                if feld not in a.get("offen", []):
                    try:
                        ordner_angaben_speichern(o, a["tags"], a["ort"], a["bundesland"], a["land"], alben=a["alben"],
                                                 entfernt=a["alben_entfernt"], offen=a.get("offen", []) + [feld])
                    except OSError:                   # Oberordner nicht beschreibbar: dann ohne Merkmal
                        pass
                break
            oben = os.path.dirname(o)
            if oben == o:
                break
            o = oben


def ordner_angaben_fuer_foto(pfad, ersatz=None):
    """Wirksame Angaben für ein Foto: vom Ordner des Fotos nach oben; je Feld gewinnt die nächste Angabe.
    {"tags": [...], "ort", "bundesland", "land", "quelle_tags", "quelle_ort"} (quelle = Ordner der Angabe).
    Schritt 339: ersatz = {Ordner: Angaben} - so, als stünden diese (noch nicht gespeicherten) Angaben dort (Tag-Editor:
    Rückfrage „Speichern und in N Fotos schreiben“ vor dem Speichern); dann ohne Zwischenspeicher."""
    ordner = os.path.dirname(os.path.abspath(pfad))
    ersatz = {os.path.normcase(os.path.abspath(k)): v for k, v in (ersatz or {}).items()}
    gemerkt = None if ersatz else _angaben_cache.get(ordner)      # Schritt 425: die Oberfläche kann ihn gerade leeren
    if gemerkt is not None:
        return gemerkt
    erg = {"tags": [], "ort": "", "bundesland": "", "land": "", "quelle_tags": "", "quelle_ort": "", "alben": [],
           "quelle_alben": [], "alben_weg": []}
    o = ordner
    while True:
        a = ersatz.get(os.path.normcase(o)) or ordner_angaben_lesen(o)
        if a.get("unlesbar"):                                 # Schritt 425: der Lauf lässt das Foto dann aus
            erg["unlesbar"] = os.path.join(o, ORDNER_ANGABEN_DATEI)
        for n in a.get("alben_entfernt", []):                # Schritt 369: herausgenommene Alben aller Ebenen
            if n.lower() not in {x.lower() for x in erg["alben_weg"]}:
                erg["alben_weg"].append(n)
        for n in a["alben"]:                                  # Schritt 329: Alben aller Ebenen zusammen
            if n.lower() not in {x.lower() for x in erg["alben"]}:
                erg["alben"].append(n)
                erg["quelle_alben"].append(o)
        if a["tags"] and not erg["quelle_tags"]:
            erg["tags"], erg["quelle_tags"] = a["tags"], o
        if any(a[k] for k in ORDNER_ANGABEN_FELDER) and not erg["quelle_ort"]:
            for k in ORDNER_ANGABEN_FELDER:
                erg[k] = a[k]
            erg["quelle_ort"] = o
        oben = os.path.dirname(o)
        if oben == o:
            break
        o = oben
    noch = {x.lower() for x in erg["alben"]}                  # was eine andere Ebene weiter verlangt, bleibt
    erg["alben_weg"] = [n for n in erg["alben_weg"] if n.lower() not in noch]
    # Schritt 425: nicht merken, was nur gerade nicht zu lesen war (Datei gesperrt, NAS kurz weg) - sonst galt es für alle
    # weiteren Fotos dieses Ordners im Lauf
    if not ersatz and not erg.get("unlesbar") and os.path.isdir(ordner):
        _angaben_cache[ordner] = erg
    return erg


ORDNER_ANGABEN_NACHGETRAGEN = "Ordner-Angaben nachgetragen"      # fester Text im CSV-Hinweis (Regel 8: deutsch)


def ordner_angaben_nachgetragen(zeile):
    """Schritt 425: Hat das Foto dieser CSV-Zeile im Lauf nur die Ordner-Angaben bekommen (übersprungen oder von der KI
    ausgelassen, Schritte 360/424)? Es wurde geschrieben, obwohl der Status „Übersprungen …“/„Fehler KI …“ heißt."""
    return ORDNER_ANGABEN_NACHGETRAGEN in str((zeile or {}).get("Hinweis") or "")


def ordner_angaben_entfernt_erledigt(ordner):
    """Schritt 369: die herausgenommenen Alben stehen in keinem Foto mehr - Merkliste leeren (die übrigen Angaben
    bleiben; ohne Angaben verschwindet die Datei)."""
    a = ordner_angaben_lesen(ordner)
    if a["alben_entfernt"]:
        ordner_angaben_speichern(ordner, a["tags"], a["ort"], a["bundesland"], a["land"], alben=a["alben"], entfernt=[])


def ordner_angaben_entfernte_unter(ordner):
    """Schritt 425: herausgenommene, noch nicht erledigte Alben dieses Ordners und seiner Unterordner - {Ordner: [Alben]}."""
    oben = _stand_schluessel(ordner)
    return {o: a["alben_entfernt"] for o, a in ordner_angaben_liste(ordner)
            if a.get("alben_entfernt") and ordner_angaben_liegt_unter(_stand_schluessel(o), oben)}


def ordner_angaben_offen(ordner, angaben=None):
    """Schritt 402: Ist von den Ordner-Angaben dieses Ordners noch etwas in die Fotos zu schreiben? (herausgenommene
    Alben, Dazugekommenes oder beim Lesen der Fotos festgestellt)"""
    a = angaben if angaben is not None else ordner_angaben_lesen(ordner)
    return bool(a.get("alben_entfernt") or a.get("offen") or ordner_angaben_stand(ordner) is False)


def ordner_angaben_offen_erledigt(ordner):
    """Schritt 402: Dazugekommenes steht jetzt in den Fotos - Merkmal „offen“ löschen (die Angaben bleiben)."""
    a = ordner_angaben_lesen(ordner)
    if a.get("offen"):
        ordner_angaben_speichern(ordner, a["tags"], a["ort"], a["bundesland"], a["land"], alben=a["alben"],
                                 entfernt=a["alben_entfernt"], offen=[])
    if ordner_angaben_stand(ordner) is False:
        _angaben_stand.pop(_stand_schluessel(ordner), None)


def ordner_angaben_als_offen_merken(ordner, felder):
    """Schritt 428: diese Felder („alben“, „tags“, „ort“) stehen nicht (mehr) in den Fotos - gelbes „!“. -> neu gemerkt?"""
    a = ordner_angaben_lesen(ordner)
    neu = [f for f in felder if f not in a.get("offen", [])]
    if not neu or a.get("unlesbar"):
        return False
    ordner_angaben_speichern(ordner, a["tags"], a["ort"], a["bundesland"], a["land"], alben=a["alben"],
                             entfernt=a["alben_entfernt"], offen=a.get("offen", []) + neu)
    return True


def ordner_angaben_fuer_fotos(pfade):
    """Schritt 392: Alben und feste Tags, die für diese Fotos gespeichert sind (eigene und geerbte Ordner-Angaben) -
    {"alben": [...], "tags": [...], "orte": [...]} ohne Doppelte. Der nächste Lauf schreibt sie wieder in die Fotos.
    Orte (Schritt 441) nur, wenn sie als offen gemerkt sind - für Fotos mit GPS gelten sie nicht."""
    erg = {"alben": [], "tags": []}
    orte = []
    ordner_angaben_cache_leeren()
    for o in sorted({os.path.dirname(os.path.abspath(p)) for p in pfade}):
        if not os.path.isdir(o):
            continue
        a = ordner_angaben_fuer_foto(os.path.join(o, "x.jpg"))
        for k in erg:
            erg[k] += [n for n in a[k] if n.lower() not in {x.lower() for x in erg[k]}]
        if ordner_angaben_ort(a) and "ort" in (ordner_angaben_lesen(a["quelle_ort"]).get("offen") or ()):
            orte += [n for n in [ordner_angaben_ort_text(a)] if n not in orte]
    return dict(erg, orte=orte)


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
        # externe Prüfung 15.12.2026: keine Verknüpfungen/Junctions auf andere Ordner
        unter[:] = sorted(u for u in unter if not os.path.islink(os.path.join(w, u))
                          and not (hasattr(os.path, "isjunction") and os.path.isjunction(os.path.join(w, u))))
        if ORDNER_ANGABEN_DATEI in dateien:
            erg.append((w, ordner_angaben_lesen(w)))
    return erg


# ---------- Schritt 352/355: Stand je Ordner - stehen die Ordner-Angaben schon in allen Fotos?
# Gemeinsam für Tag-Editor und Fenster „Ordner-Angaben“ (Nutzer 13.12.2026: Punkte im Ordnerbaum in Ampelfarben, in
# beiden Fenstern gleich). Nur im Speicher: gilt, bis das Programm endet oder Angaben gespeichert werden.
_angaben_stand = {}


def _stand_schluessel(ordner):
    return os.path.normcase(os.path.abspath(ordner))


def ordner_angaben_liegt_unter(pfad, ordner):
    """Schritt 375 (externe Prüfung H2): liegt der (normierte) Pfad im (normierten) Ordner oder ist er es selbst?
    Auch für eine Laufwerkswurzel: „f:\\“ endet schon auf „\\“ - „+ os.sep“ ergab „f:\\\\“, das passte nie (wie
    Schritt 269)."""
    return pfad == ordner or pfad.startswith(ordner.rstrip("\\/") + os.sep)


def ordner_angaben_stand(ordner):
    """True = Angaben stehen in allen Fotos (samt Unterordnern), False = fehlen noch, None = nicht geprüft."""
    return _angaben_stand.get(_stand_schluessel(ordner))


def ordner_angaben_staende():
    """Schritt 425: alle gemerkten Stände (Kopie) - um zu sehen, ob sich durch neues Lesen etwas geändert hat."""
    return dict(_angaben_stand)


def ordner_angaben_stand_leeren(ordner=None):
    """Ohne Ordner: alles vergessen. Mit Ordner (dort wurde gespeichert): den Ordner, seine Unterordner und seine
    Oberordner vergessen - für alle drei gilt jetzt etwas anderes."""
    if ordner is None:
        _angaben_stand.clear()
        return
    o = _stand_schluessel(ordner)
    for k in list(_angaben_stand):
        if ordner_angaben_liegt_unter(k, o) or ordner_angaben_liegt_unter(o, k):
            del _angaben_stand[k]


def ordner_angaben_stand_merken(basis, pfade, betroffen):
    """Nach dem Lesen ALLER Fotos von basis samt Unterordnern: für basis und jeden Unterordner, der eigene Angaben hat,
    merken, ob noch Fotos fehlen (betroffen = Fotos, denen noch etwas fehlt oder aus denen noch ein Album heraus muss). Gibt
    die gemerkten Ordner zurück."""
    b = _stand_schluessel(basis)
    offen = [_stand_schluessel(p) for p in betroffen]
    ordner = {b}
    for p in pfade:
        o = os.path.dirname(_stand_schluessel(p))
        while ordner_angaben_liegt_unter(o, b) and o not in ordner:
            ordner.add(o)
            o = os.path.dirname(o)
    erg = []
    for o in ordner:
        if os.path.isfile(os.path.join(o, ORDNER_ANGABEN_DATEI)):
            _angaben_stand[o] = not any(ordner_angaben_liegt_unter(p, o) for p in offen)
            if _angaben_stand[o]:                           # Schritt 402: nichts mehr offen
                try:
                    ordner_angaben_offen_erledigt(o)
                    # Schritt 425: auch kein herausgenommenes Album mehr in den Fotos (z. B. im Tag-Editor umbenannt) -
                    # sonst blieb das gelbe „!“ bis zum nächsten Lauf, obwohl alle Fotos stimmten
                    ordner_angaben_entfernt_erledigt(o)
                except OSError:
                    pass
            erg.append(o)
    return erg


def ordner_angaben_album_umbenennen(wurzel, alt, neu, speichern=False):
    """Schritt 364: Ordner (für einen Lauf über wurzel: darin, darunter, darüber), deren eigene Ordner-Angaben das Album
    „alt“ (oder ein Unteralbum) enthalten - mit speichern=True dort umbenennen. Gibt die Ordner zurück."""
    erg = []
    for o, ang in ordner_angaben_liste(wurzel):
        neu_liste, geaendert = [], False
        for k in ang.get("alben", []):
            n = ft_alben.album_umbenannt(k, alt, neu)
            geaendert = geaendert or (n is not None and n != k)
            if n is not None:
                k = n
            if k.lower() not in {x.lower() for x in neu_liste}:
                neu_liste.append(k)
        if geaendert:
            erg.append(o)
            if speichern:
                ordner_angaben_speichern(o, ang["tags"], ang["ort"], ang["bundesland"], ang["land"], alben=neu_liste,
                                         offen=ang.get("offen", []))      # Schritt 402: die Fotos werden mit umbenannt
    return erg
