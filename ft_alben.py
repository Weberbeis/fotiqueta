"""Fotiqueta: Alben als Tags in der Datei (Schritt 329).

Nutzer 13.12.2026: „Ich habe das Sortieren in Alben aufgegeben, weil ein Programmwechsel die ganze Arbeit umsonst
gemacht hat. Ich möchte etwas Dauerhaftes bauen.“ Ein Album ist deshalb hier KEIN Eintrag in einer Datenbank, sondern ein
hierarchischer Tag in der Datei selbst: „Album/Italien 2024“ (digiKam-TagsList, Lightroom-HierarchicalSubject „Album|…“,
dazu der Name als Schlagwort in Subject/IPTC-Keywords). Jede Fotoverwaltung, die Schlagwörter liest, sieht ihn; ein Foto
kann in beliebig vielen Alben sein und bleibt doch EINE Datei an EINEM Ort.

- Der Name des Zweigs folgt der Sprache der Tags (inhalt\\<kürzel>\\allgemein.json „album_zweig“: Album / Album / Álbum).
  Erkannt werden alle bekannten Schreibweisen, damit ein Wechsel der Tag-Sprache vorhandene Alben nicht „vergisst“.
- Album-Namen sind geschützt wie Personen- und Tiernamen: kein KI-Lauf, kein „Alle Tags ersetzen“, keine Unerwünscht-
  oder Synonym-Regel nimmt sie heraus; sie gehen nicht als Inhalt an die KI (ft_tags.personennamen_von).
- „Album exportieren“ kopiert die Fotos eines Albums in einen eigenen Ordner (z. B. für ein Fotobuch) - die Originale
  bleiben, wo sie sind; der Export lässt sich jederzeit löschen und neu erzeugen.

Nur Logik, keine Oberfläche; bewusst ohne Import von ft_tags/ft_exiftool (ft_tags nutzt dieses Modul).
Texte der Oberfläche: sprachen\\<kürzel>\\alben.json (gui_alben).
"""
import os
import re
import shutil
import hashlib
import ft_inhalt

# Bekannte Namen des Zweigs (klein) - zusätzlich zum Namen in der gewählten Tag-Sprache
ALBUM_ZWEIG_BEKANNT = ("album", "álbum")
# Felder mit Pfaden: (ExifTool-Name zum Schreiben, Schlüssel im JSON, Trenner, immer anlegen?)
ALBUM_PFAD_FELDER = (("XMP:TagsList", "TagsList", "/", True), ("XMP-lr:HierarchicalSubject", "HierarchicalSubject", "|", True),
                     ("XMP-microsoft:LastKeywordXMP", "LastKeywordXMP", "/", False),
                     ("XMP-mediapro:CatalogSets", "CatalogSets", "|", False))


def _liste(wert):
    if wert is None or wert == "":
        return []
    teile = wert if isinstance(wert, list) else [wert]
    return [str(t).strip() for t in teile if str(t).strip()]


def album_zweig():
    """Name des Zweigs in der Sprache der Tags („Album“, en „Album“, es „Álbum“)."""
    return ft_inhalt.text("allgemein", "album_zweig", ersatz="Album").strip() or "Album"


def album_zweig_namen():
    return {album_zweig().lower(), *ALBUM_ZWEIG_BEKANNT}


MAX_EBENEN = 3        # Album + höchstens zwei Unteralben (Nutzer 13.12.2026: „max. 2-3 … damit das händelbar bleibt“)


def ist_album_pfad(teile):
    """Liegt dieser Pfad (Liste der Teile) unter dem Album-Zweig - ein Album oder Unteralbum (höchstens MAX_EBENEN)?"""
    return (2 <= len(teile) <= 1 + MAX_EBENEN and str(teile[0]).strip().lower() in album_zweig_namen()
            and all(str(t).strip() for t in teile[1:]))


def album_name_sauber(name):
    """Eine Ebene: Leerraum zusammenfassen; „/“ und „|“ sind Trenner der Hierarchie und werden zu „-“."""
    return " ".join(str(name or "").replace("/", "-").replace("|", "-").split())


def album_schluessel(eingabe):
    """Eingabe → Album-Schlüssel („Venezuela/Venezuela 2019“). Ebenen getrennt mit „/“, „|“ oder „›“. Unteralben
    bekommen einen sprechenden Namen (Nutzerentscheid, Variante c): „Venezuela/2019“ → „Venezuela/Venezuela 2019“ - so ist
    auch das Schlagwort allein eindeutig. Steht der Name der Ebene darüber schon drin, bleibt die Eingabe. Mehr als
    MAX_EBENEN Ebenen werden zur letzten zusammengefasst (nichts geht verloren). Leer → ''."""
    teile = [album_name_sauber(t) for t in re.split(r"[/|›]", str(eingabe or ""))]
    teile = [t for t in teile if t]
    if len(teile) > MAX_EBENEN:
        teile = teile[:MAX_EBENEN - 1] + [" ".join(teile[MAX_EBENEN - 1:])]
    voll = []
    for t in teile:
        if voll and voll[-1].lower() not in t.lower():
            t = f"{voll[-1]} {t}"
        voll.append(t)
    return "/".join(voll)


def album_ebenen(schluessel):
    return [t for t in str(schluessel or "").split("/") if t]


def album_anzeige(schluessel):
    """Name zum Anzeigen: die letzte Ebene (dank sprechender Namen eindeutig, z. B. „Venezuela 2019“)."""
    e = album_ebenen(schluessel)
    return e[-1] if e else ""


def album_anzeige_lang(schluessel):
    """Ganzer Weg zum Anzeigen: „Venezuela › Venezuela 2019“ (wieder eingebbar)."""
    return " › ".join(album_ebenen(schluessel))


def album_umbenannt(schluessel, alt, neu):
    """Schritt 364 (Nutzer 13.12.2026: „Umbenennen einbauen – das vermeidet Fehler vom Benutzer“): neuer Schlüssel
    eines Albums oder Unteralbums, wenn „alt“ zu „neu“ wird - oder None, wenn es nicht darunter liegt. Sprechende Namen
    der Unteralben ziehen mit: „Venezuela/Venezuela 2019“ mit Venezuela → Südamerika wird „Südamerika/Südamerika 2019“."""
    k, a, n = album_ebenen(schluessel), album_ebenen(album_schluessel(alt)), album_ebenen(album_schluessel(neu))
    if not a or not n or [x.lower() for x in k[:len(a)]] != [x.lower() for x in a]:
        return None
    # Schritt 375 (externe Prüfung M4): nur ein ganzes Wort am Anfang zieht mit („Art Basel“ → „Kunst Basel“), nicht
    # eine zufällig gleiche Buchstabenfolge („Artikel“ blieb sonst als „Kunstikel“)
    rest = [n[-1] + r[len(a[-1]):] if r.lower().startswith(a[-1].lower() + " ") else r for r in k[len(a):]]
    return album_schluessel("/".join(n + rest))


def album_schreibweisen(schluessel):
    """Schritt 425: ein Schlüssel (klein) so, wie er dasteht, und so, wie Fotiqueta ihn schreibt - aus einem anderen
    Programm kommt auch „Urlaub/Strand“ ohne den sprechenden Namen „Urlaub Strand“."""
    return {k.lower() for k in (str(schluessel or "").strip(), album_schluessel(schluessel)) if k}


def ist_im_album(schluessel_foto, album):
    """Gehört ein Foto (seine Album-Schlüssel) zu „album“ - selbst oder über ein Unteralbum?"""
    a = str(album or "").lower()
    return bool(a) and any(k.lower() == a or k.lower().startswith(a + "/") for k in schluessel_foto)


def alben_von(meta):
    """Album-Schlüssel eines Fotos („Italien 2024“, „Venezuela/Venezuela 2019“), Reihenfolge wie gefunden, ohne
    Doppelte, Schreibweise wie in der Datei."""
    erg, gesehen = [], set()
    for _, schl, tr, _ in ALBUM_PFAD_FELDER:
        for p in _liste(meta.get(schl)):
            teile = [x.strip() for x in p.split(tr)]
            if ist_album_pfad(teile):
                k = "/".join(teile[1:])
                if k.lower() not in gesehen:
                    gesehen.add(k.lower())
                    erg.append(k)
    return erg


def _ohne_doppelte(namen):
    """Album-Schlüssel ohne Doppelte (ohne Groß-/Kleinschreibung), erste Schreibweise gilt."""
    erg, gesehen = [], set()
    for n in namen:
        n = album_schluessel(n)
        if n and n.lower() not in gesehen:
            gesehen.add(n.lower())
            erg.append(n)
    return erg


def album_namen_klein(meta):
    """Alle Namen aller Ebenen der Alben eines Fotos (klein) - geschützt wie Personennamen."""
    return {e.lower() for k in alben_von(meta) for e in album_ebenen(k)}


def alben_listen(meta, dazu=(), weg=(), basis=None, bleibt=()):
    """Neue Feldinhalte, wenn ein Foto in die Alben „dazu“ kommt und aus „weg“ herausfällt (Schlüssel oder Eingaben
    wie „Venezuela/2019“; „weg“ nimmt auch die Unteralben mit - außer denen in „bleibt“, Schritt 425).
    basis: schon geplante Felder ({ExifTool-Name: [werte]}, z. B. aus dem Tag-Editor) - sie gelten statt der Datei.
    Gibt nur geänderte Felder zurück ({ExifTool-Name: [werte]}); IPTC-Keywords bildet der Aufrufer aus XMP:Subject.
    Geschrieben wird je Album EIN Pfad („Album/Venezuela/Venezuela 2019“), als Schlagwörter alle Ebenen („Venezuela“,
    „Venezuela 2019“). Regeln wie bei den Tiernamen: fehlt TagsList/HierarchicalSubject, werden sie mit den vorhandenen
    Schlagwörtern angelegt (digiKam liest die TagsList zuerst - stünde dort nur das Album, fehlten die übrigen Tags)."""
    basis = basis or {}
    vorhanden = {k.lower(): k for k in alben_von(meta)}
    dazu = _ohne_doppelte(dazu)
    dazu_klein = {k.lower() for k in dazu}
    weg_klein = {s for w in weg if album_schluessel(w) for s in album_schreibweisen(w)}
    bleibt_klein = {str(k).lower() for k in bleibt or ()}
    weg_treffer = {v for v in vorhanden if v not in dazu_klein and v not in bleibt_klein
                   and any(v == w or v.startswith(w + "/") for w in weg_klein)}
    neu = [k for k in dazu if k.lower() not in vorhanden]
    if not neu and not weg_treffer:
        return {}

    def aktuell(feld, schl):
        return list(basis[feld]) if feld in basis else _liste(meta.get(schl))

    subject_alt = aktuell("XMP:Subject", "Subject")
    alle_namen = album_namen_klein(meta)
    zweig = album_zweig()
    erg, andere_blaetter = {}, set()
    for feld, schl, tr, immer in ALBUM_PFAD_FELDER:
        alt = aktuell(feld, schl)
        for p in alt:
            teile = [x.strip() for x in p.split(tr)]
            if not ist_album_pfad(teile):
                andere_blaetter.add(teile[-1].lower())
        if not alt and (not immer or not neu):
            continue
        if not alt:
            alt_basis = [t for t in subject_alt if t.lower() not in alle_namen]     # Feld neu: Schlagwörter hinein
        else:
            alt_basis = alt

        def album_von(p):
            teile = [x.strip() for x in p.split(tr)]
            return "/".join(teile[1:]).lower() if ist_album_pfad(teile) else None
        rest = [p for p in alt_basis if album_von(p) not in weg_treffer]
        # vorhandene Schreibweise des Zweigs behalten („album/…“ bleibt klein)
        w = next((p.split(tr)[0].strip() for p in alt if album_von(p) is not None), zweig)
        schon = {p.lower() for p in rest}
        neu_liste = rest + [w + tr + tr.join(album_ebenen(k)) for k in neu
                            if (w + tr + tr.join(album_ebenen(k))).lower() not in schon]
        if neu_liste != aktuell(feld, schl):
            erg[feld] = neu_liste
    # Schlagwörter: alle Ebenen der neuen Alben hinein; Namen entfernter Alben nur heraus, wenn kein verbleibendes
    # Album und kein anderer Zweig sie noch trägt
    bleiben = {e.lower() for k in list(vorhanden.values()) + neu if k.lower() not in weg_treffer
               for e in album_ebenen(k)}
    weg_namen = {e.lower() for k in weg_treffer for e in album_ebenen(vorhanden[k])} - bleiben - andere_blaetter
    subject = [t for t in subject_alt if t.lower() not in weg_namen]
    klein = {t.lower() for t in subject}
    for k in neu:
        for e in album_ebenen(k):
            if e.lower() not in klein:
                subject.append(e)
                klein.add(e.lower())
    if subject != subject_alt:
        erg["XMP:Subject"] = subject
    return erg


def alben_im_bestand(metas):
    """{Schlüssel: Anzahl Fotos} über viele Fotos - Unteralben zählen beim übergeordneten Album mit (Schreibweise: die
    häufigste), nach Schlüssel sortiert."""
    zaehl, schreib = {}, {}
    for meta in metas:
        im_foto = set()
        for k in alben_von(meta):
            e = album_ebenen(k)
            for i in range(1, len(e) + 1):
                teil = "/".join(e[:i])
                if teil.lower() in im_foto:
                    continue
                im_foto.add(teil.lower())
                zaehl[teil.lower()] = zaehl.get(teil.lower(), 0) + 1
                schreib.setdefault(teil.lower(), {}).setdefault(teil, 0)
                schreib[teil.lower()][teil] += 1
    return {max(schreib[k], key=schreib[k].get): zaehl[k] for k in sorted(zaehl)}


# ------------------------------------------------------------------ Album exportieren
def _sicherer_ordnername(name):
    """Album-Name als Ordnername (Windows): verbotene Zeichen weg, kein Punkt/Leerzeichen am Ende."""
    n = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", name).strip().rstrip(". ")
    n = n[:120].rstrip(". ")
    # Schritt 375 (externe Prüfung): von Windows reservierte Gerätenamen (auch mit Endung: „CON.x“) gehen nicht als Ordner
    if re.fullmatch(r"(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(\..*)?", n, re.IGNORECASE):
        n = "_" + n
    return n or "Album"


def export_ordner(ziel_basis, album):
    """Zielordner eines Albums: <ziel_basis>\\<Name der letzten Ebene> („Venezuela 2019“)."""
    return os.path.join(ziel_basis, _sicherer_ordnername(album_anzeige(album_schluessel(album)) or str(album)))


def ist_innerhalb(pfad, ordner):
    """Liegt pfad in ordner (oder ist ordner selbst)? Ohne Groß-/Kleinschreibung, verschiedene Laufwerke = nein."""
    if not pfad or not ordner:
        return False
    a = os.path.normcase(os.path.abspath(pfad))
    b = os.path.normcase(os.path.abspath(ordner))
    try:
        return os.path.commonpath([a, b]) == b
    except ValueError:
        return False


def _begleitdateien(pfad):
    """XMP-Begleitdateien eines Fotos („foto.jpg.xmp“ oder „foto.xmp“), die es gibt."""
    stamm = os.path.splitext(pfad)[0]
    erg, gesehen = [], set()
    for p in (pfad + ".xmp", stamm + ".xmp", pfad + ".XMP", stamm + ".XMP"):
        # externe Prüfung 15.12.2026: unter Windows sind „.xmp“ und „.XMP“ dieselbe Datei - nur einmal
        if os.path.isfile(p) and os.path.normcase(os.path.abspath(p)) not in gesehen:
            gesehen.add(os.path.normcase(os.path.abspath(p)))
            erg.append(p)
    return erg


def _gleiche_datei(a, b):
    """Byte für Byte gleich (erst Größe, dann MD5)."""
    if os.path.getsize(a) != os.path.getsize(b):
        return False

    def md5(p):
        h = hashlib.md5()
        with open(p, "rb") as f:
            for teil in iter(lambda: f.read(1 << 20), b""):
                h.update(teil)
        return h.digest()
    return md5(a) == md5(b)


def _kopiere_ganz(quelle, ziel):
    """Externe Prüfung 15.12.2026: erst als „.fotiqueta_tmp“ kopieren, dann umbenennen - ein Abbruch ließ sonst eine
    halbe Datei unter dem richtigen Namen im Export-Ordner (die dann als „schon exportiert“ galt)."""
    tmp = os.path.join(os.path.dirname(ziel), "." + os.path.basename(ziel) + ".fotiqueta_tmp")
    try:
        shutil.copy2(quelle, tmp)
        if os.path.exists(ziel):
            raise FileExistsError(ziel)
        os.replace(tmp, ziel)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def album_exportieren(pfade, ziel_basis, album, fortschritt=None, abbruch=None):
    """Fotos eines Albums nach <ziel_basis>\\<Album> KOPIEREN (Dateidatum bleibt, Begleitdateien kommen mit).
    Nie überschreiben: eine Byte für Byte gleiche Datei gleichen Namens gilt als schon exportiert, sonst bekommt die Kopie
    „_2“, „_3“ … angehängt. Gibt {"ziel", "kopiert", "schon_da", "fehler": [(pfad, text)], "abgebrochen"} zurück."""
    ziel = export_ordner(ziel_basis, album)
    os.makedirs(ziel, exist_ok=True)
    erg = {"ziel": ziel, "kopiert": 0, "schon_da": 0, "fehler": [], "abgebrochen": False}
    for nr, quelle in enumerate(pfade, 1):
        if abbruch and abbruch():
            erg["abgebrochen"] = True
            break
        try:
            if ist_innerhalb(quelle, ziel):
                erg["schon_da"] += 1                       # Foto liegt schon im Export-Ordner
                continue
            name = os.path.basename(quelle)
            stamm, endung = os.path.splitext(name)
            dateien = [(quelle, name)] + [(b, os.path.basename(b)) for b in _begleitdateien(quelle)]
            z, nr_name = os.path.join(ziel, name), 1
            while os.path.exists(z):
                if _gleiche_datei(z, quelle):              # externe Prüfung 15.12.2026: Inhalt, nicht nur Größe
                    break
                nr_name += 1
                z = os.path.join(ziel, f"{stamm}_{nr_name}{endung}")
            if os.path.exists(z):
                erg["schon_da"] += 1
                continue
            _kopiere_ganz(quelle, z)
            neu_stamm = os.path.splitext(os.path.basename(z))[0]
            for b, bname in dateien[1:]:
                bz = os.path.join(ziel, bname.replace(stamm, neu_stamm, 1))
                if not os.path.exists(bz):
                    _kopiere_ganz(b, bz)
            erg["kopiert"] += 1
        except OSError as e:
            erg["fehler"].append((quelle, str(e)))
        if fortschritt:
            fortschritt(nr, len(pfade))
    return erg


def plan_ergaenzen(plan, meta, alben, weg=()):
    """KI-Lauf (Ordner-Angaben): die Alben des Ordners in den geplanten Feldern ergänzen (plan aus ft_tags.plane_tags).
    Fehlende TagsList/HierarchicalSubject werden mit den Schlagwörtern angelegt. Gibt die neu hinzugekommenen Alben
    zurück (für Hinweis/CSV); die übrigen Felder des Plans bleiben unberührt."""
    if not alben and not weg:
        return []
    basis = {"XMP:Subject": list(plan["subject"])}
    if plan.get("tagslist") is not None:
        basis["XMP:TagsList"] = list(plan["tagslist"])
    if plan.get("hierarchicalsubject") is not None:
        basis["XMP-lr:HierarchicalSubject"] = list(plan["hierarchicalsubject"])
    neu = alben_listen(meta, dazu=alben or (), weg=weg or (), basis=basis)     # Schritt 369: weg = herausgenommene
    if "XMP:Subject" in neu:
        plan["subject"] = neu["XMP:Subject"]
    if "XMP:TagsList" in neu:
        plan["tagslist"] = neu["XMP:TagsList"]
    if "XMP-lr:HierarchicalSubject" in neu:
        plan["hierarchicalsubject"] = neu["XMP-lr:HierarchicalSubject"]
    # externe Prüfung 15.12.2026: LastKeywordXMP/CatalogSets (nur wenn das Foto sie hat - alben_listen legt sie nie
    # an) mitführen; vorher blieb ein herausgenommenes Album dort stehen („Zombie-Album“)
    if "XMP-microsoft:LastKeywordXMP" in neu:
        plan["lastkeywordxmp"] = neu["XMP-microsoft:LastKeywordXMP"]
    if "XMP-mediapro:CatalogSets" in neu:
        plan["catalogsets"] = neu["XMP-mediapro:CatalogSets"]
    # Schritt 375 (externe Prüfung M1): mit den ganzen Schlüsseln vergleichen - die einzelnen Ebenen („venezuela“,
    # „venezuela 2019“) enthielten nie „venezuela/venezuela 2019“, ein Unteralbum hieß in jedem Lauf wieder „neu“
    vorhanden = {k.lower() for k in alben_von(meta)}
    return [n for n in _ohne_doppelte(alben or ()) if n.lower() not in vorhanden]


def alben_herauszunehmen(schluessel_foto, weg, bleibt=()):
    """Welche Alben eines Fotos (Schlüssel) mit den herausgenommenen Alben „weg“ herausfallen - samt Unteralben.
    Schritt 425 (Code-Durchsicht): „bleibt“ = was die Ordner-Angaben weiter verlangen. Oben „Urlaub“ herausgenommen, im
    Unterordner weiter „Urlaub › Urlaub Strand“: das Unteralbum bleibt - vorher galt es in jedem Lauf wieder als „noch
    herauszunehmen“ (das gelbe „!“ ging nie weg), und „In die Fotos schreiben …“ nahm es wirklich heraus."""
    bleibt_klein = {str(k).lower() for k in bleibt or ()}
    return [k for k in schluessel_foto
            if k.lower() not in bleibt_klein and any(ist_im_album([k], w) for w in weg or ())]


def alben_weg_im_foto(meta, weg, bleibt=()):
    """Schritt 369: welche der herausgenommenen Alben (samt Unteralben) stehen im Foto? bleibt: alben_herauszunehmen."""
    return alben_herauszunehmen(alben_von(meta), weg, bleibt)


def alben_aus_angaben(liste, wurzel):
    """Schritt 340 (Seite „Alben“): aus ft_ordnerangaben.ordner_angaben_liste [(Ordner relativ zum Bilderordner,
    [Album-Anzeigen])] - nur Ordner mit Alben; Ordner über dem Bilderordner mit „..“ (sie gelten auch hier)."""
    erg = []
    for ordner, angaben in liste or []:
        alben = [album_anzeige_lang(a) for a in (angaben or {}).get("alben", [])]
        if not alben:
            continue
        try:
            rel = os.path.relpath(ordner, wurzel)
        except ValueError:
            rel = ordner
        erg.append(("." if rel == "." else rel, alben))
    return erg


def alben_offen_aus_angaben(liste, wurzel):
    """Schritt 402: Ordner, deren Album-Änderung noch nicht in den Fotos steht - [(Ordner relativ, [herausgenommene
    Album-Anzeigen])]; leere Liste = nur Dazugekommenes."""
    erg = []
    for ordner, angaben in liste or []:
        a = angaben or {}
        weg = [album_anzeige_lang(k) for k in a.get("alben_entfernt", [])]
        if not weg and "alben" not in a.get("offen", []):
            continue
        try:
            rel = os.path.relpath(ordner, wurzel)
        except ValueError:
            rel = ordner
        erg.append((rel, weg))
    return erg


def alben_anzahl(eintraege):
    """Verschiedene Alben (ohne Groß-/Kleinschreibung) über alle Ordner."""
    return len({a.lower() for _, alben in eintraege for a in alben})
