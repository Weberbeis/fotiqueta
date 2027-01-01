"""Fotiqueta: Haustiere wiedererkennen (seit Schritt 186) - alles lokal, ohne Grafikkarte.

Modelle (Ordner „modelle“ neben dem Programm, beide Apache 2.0):
  NanoDet-Plus (opencv_zoo, `object_detection_nanodet_2022nov.onnx`, 3,8 MB) findet Hunde und Katzen (COCO-Klassen
  15/16). Die Art („Hund“/„Katze“) ist unzuverlässig (liegende braune Hunde wurden oft „Katze“) - deshalb werden beide
  Klassen gleich behandelt und nie als Tag geschrieben.
  DINOv2 small (int8, `dinov2_small_int8.onnx`, 24,4 MB) berechnet je Tier einen „Fingerabdruck“ (384 Zahlen):
  CLS-Token der ENGEN Box, Original + gespiegelt addiert (Blindtest 28.11.2026: gleiches Tier in anderer Umgebung
  Ø 0,51, anderes Tier in gleicher Umgebung Ø 0,35; ein Quadrat mit Rand oder das Mittel der Bildfelder misst
  dagegen vor allem die Umgebung). ~0,12 s je Foto.

Aufbau wie ft_gesichter (gleiche Schnittstelle für das Fenster): TierDaten erbt von ft_gesichter.OrdnerDaten,
TierVorschlaege von ft_gesichter.Vorschlaege. Daten in %APPDATA%\\Fotiqueta\\Tiere (Lernsammlung sammlung.npz,
je Ordner ordner_<kennung>). Vorhandene Namen = Tags „Haustiere/Name“ - einem Tier zugeordnet nur, wenn im Foto genau ein
Tier gefunden wurde und genau ein Tiername steht (Tags haben keinen Rahmen).
"""
import json
import ft_sprache                      # Schritt 227: Meldungen aus sprachen\<kürzel>\
import os
import time

import numpy as np

import collections

import ft_einstellungen as E
import ft_exiftool
import ft_gesichter
import ft_sicherung
import ft_tags
import ft_zahlen
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung

DETEKTOR_DATEI = "object_detection_nanodet_2022nov.onnx"
MERKMAL_DATEI = "dinov2_small_int8.onnx"
DIM = 384
EINGABE = 416                     # feste Eingabegröße von NanoDet-Plus 416
KLASSEN = (15, 16)                # COCO: Katze, Hund
FUND_GRENZE = 0.35                # wie opencv_zoo; Fehlfunde fallen über die Ähnlichkeit weg (bleiben unter 0,30)
NMS_GRENZE = 0.6
INNEN_GRENZE = 0.7                # Schritt 194: liegt ein Rahmen zu mehr als 70 % in einem besseren -> Doppelfund
DOPPELT_ABSTAND = 0.15            # Schritt 194: so viel ähnlicher einem im Foto vergebenen Namen -> kein Ersatzname
UNTERGRENZE = 40                  # kürzere Seite (Pixel im geladenen Bild) - kleiner wird gar nicht gespeichert
AUSSCHNITT_PX = 170
ABSTAND = 0.15                    # sicherer Vorschlag: so viel Abstand zum zweitähnlichsten Tier (Blindtest)
VORSCHLAG_STUFEN = {-2: (0.55, 0.45), -1: (0.50, 0.40), 0: (0.45, 0.35), 1: (0.42, 0.32), 2: (0.40, 0.30)}
GRUPPEN_STUFEN = {-2: 0.65, -1: 0.60, 0: 0.55, 1: 0.50, 2: 0.45}
DATEN_VERSION = 3                 # 2 = Schritt 191 (Schärfe je Tier), 3 = Schritt 194 (Doppelfunde zusammengelegt) -
#                                   ältere Daten werden einmal neu durchsucht, geschriebene Namen bleiben (Schritt 193)
NAMEN_PAKET = 400

MEAN_BGR = np.array([103.53, 116.28, 123.675], np.float32)
STD_BGR = np.array([57.375, 57.12, 58.395], np.float32)
MEAN_RGB = np.array([0.485, 0.456, 0.406], np.float32)
STD_RGB = np.array([0.229, 0.224, 0.225], np.float32)


# ------------------------------------------------------------------ Pfade und Modelle
def _er_text(*pfad, **werte):
    """Schritt 227 (Regel 8): Fortschritt und Meldungen der Erkennung (sprachen\\<sprache>\\erkennung.json)."""
    return ft_sprache.text("erkennung", *pfad, **werte)


def verfuegbar():
    """(True, '') oder (False, Grund) - Modelle und onnxruntime vorhanden?"""
    for d in (DETEKTOR_DATEI, MERKMAL_DATEI):
        if not os.path.isfile(ft_gesichter.modell_pfad(d)):
            return False, _er_text("modell_fehlt", datei=d)
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False, _er_text("onnx")
    return True, ""


def daten_ordner():
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Fotiqueta", "Tiere")


# ------------------------------------------------------------------ Finden (NanoDet)
_punkte = {}


def _anker():
    if not _punkte:
        for stride in (8, 16, 32):
            n = EINGABE // stride
            ys, xs = np.mgrid[0:n, 0:n]
            off = 0.5 * (stride - 1)
            _punkte[n * n] = (np.stack([xs.ravel() * stride + off, ys.ravel() * stride + off], 1)
                              .astype(np.float32), stride)
    return _punkte


def _nms(b, s):
    """b = (x1, y1, x2, y2)."""
    reihe = s.argsort()[::-1]
    behalten = []
    flaeche = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    while reihe.size:
        i = reihe[0]
        behalten.append(int(i))
        r = reihe[1:]
        xx1 = np.maximum(b[i, 0], b[r, 0]); yy1 = np.maximum(b[i, 1], b[r, 1])
        xx2 = np.minimum(b[i, 2], b[r, 2]); yy2 = np.minimum(b[i, 3], b[r, 3])
        schnitt = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
        # Schritt 194 (Nutzer: Doppelfund ganzer Hund + Kopf, der Kopf hatte schon seinen Namen, der ganze Hund bekam
        # einen anderen): auch Rahmen verwerfen, die zum größten Teil IN einem besseren liegen (wie bei den Gesichtern).
        # Bewusste Abwägung (Nutzer 29.11.2026): ein kleines zweites Tier ganz auf/vor einem großen fällt dabei mit weg
        innen = schnitt / (np.minimum(flaeche[i], flaeche[r]) + 1e-6)
        reihe = r[(schnitt / (flaeche[i] + flaeche[r] - schnitt + 1e-6) < NMS_GRENZE) & (innen <= INNEN_GRENZE)]
    return behalten


def finde_tiere(bild):
    """Hunde/Katzen im (gedrehten, RGB) Bild: [(box (x, y, w, h) als float32, sicherheit)], beste zuerst."""
    from PIL import Image
    sess = ft_gesichter._sitzung(DETEKTOR_DATEI)
    w, h = bild.size
    f = EINGABE / max(w, h)
    nw, nh = max(1, round(w * f)), max(1, round(h * f))
    feld = np.empty((EINGABE, EINGABE, 3), np.float32)
    feld[:] = MEAN_BGR                                 # Rand = Mittelwert (nach dem Normieren 0)
    feld[:nh, :nw] = np.asarray(bild.resize((nw, nh), Image.BILINEAR), np.float32)[:, :, ::-1]
    x = ((feld - MEAN_BGR) / STD_BGR).transpose(2, 0, 1)[None]
    aus = sess.run(None, {sess.get_inputs()[0].name: x})
    cls = {a.shape[1]: a[0] for a in aus if a.shape[2] == 80}      # Klassen-Werte (schon 0..1) je Stufe
    reg = {a.shape[1]: a[0] for a in aus if a.shape[2] == 32}      # 4 Seiten x 8 Abstands-Stufen
    boxen, werte = [], []
    for n, (pkt, stride) in _anker().items():
        if n not in cls or n not in reg:
            continue
        beste = cls[n][:, KLASSEN].max(1)
        wahl = beste >= FUND_GRENZE
        if not wahl.any():
            continue
        r = reg[n][wahl].reshape(-1, 8)
        r = np.exp(r - r.max(1, keepdims=True))
        d = ((r / r.sum(1, keepdims=True)) @ np.arange(8, dtype=np.float32)).reshape(-1, 4) * stride
        p = pkt[wahl]
        boxen.append(np.stack([p[:, 0] - d[:, 0], p[:, 1] - d[:, 1], p[:, 0] + d[:, 2], p[:, 1] + d[:, 3]], 1))
        werte.append(beste[wahl])
    if not boxen:
        return []
    b = np.clip(np.concatenate(boxen), 0, EINGABE) / f
    b[:, [0, 2]] = np.clip(b[:, [0, 2]], 0, w)
    b[:, [1, 3]] = np.clip(b[:, [1, 3]], 0, h)
    s = np.concatenate(werte)
    erg = []
    for i in _nms(b, s):
        x1, y1, x2, y2 = b[i]
        erg.append((np.array([x1, y1, x2 - x1, y2 - y1], np.float32), float(s[i])))
    return erg


# ------------------------------------------------------------------ Fingerabdruck (DINOv2)
def _cls(ausschnitt):
    from PIL import Image
    sess = ft_gesichter._sitzung(MERKMAL_DATEI)
    x = np.asarray(ausschnitt.resize((224, 224), Image.BICUBIC), np.float32) / 255.0
    x = ((x - MEAN_RGB) / STD_RGB).transpose(2, 0, 1)[None]
    return sess.run(None, {"pixel_values": x})[0][0][0]


def fingerabdruck(bild, box):
    """CLS-Token der engen Box, Original + gespiegelt, auf Länge 1."""
    from PIL import Image
    x, y, w, h = (float(v) for v in box)
    eng = bild.crop((int(x), int(y), int(round(x + w)), int(round(y + h))))
    v = _cls(eng) + _cls(eng.transpose(Image.FLIP_LEFT_RIGHT))
    return (v / (np.linalg.norm(v) + 1e-9)).astype(np.float32)


SCHAERFE_SEITE = 224              # Schritt 191: Tier vor dem Messen auf diese Größe (vergleichbar über Fotogrößen)


def tier_schaerfe(bild, box):
    """Schritt 191: Schärfe des Tiers - Laplace-Varianz der engen Box, auf 224 x 224 gebracht (eigene Skala, nicht
    vergleichbar mit der Schärfe ganzer Fotos oder der Gesichter). Schritt 193 (Code-Prüfung): kleinere Ausschnitte
    werden NICHT hochgerechnet - das Hochskalieren machte kleine, scharfe Tiere weich (Wert 5 statt 40) und die
    Mindestschärfe wirkte als versteckter Größenfilter."""
    from PIL import Image, ImageFilter, ImageStat
    x, y, w, h = (float(v) for v in box)
    grau = bild.crop((int(x), int(y), int(round(x + w)), int(round(y + h)))).convert("L")
    if min(grau.size) > SCHAERFE_SEITE:
        grau = grau.resize((SCHAERFE_SEITE, SCHAERFE_SEITE), Image.BILINEAR)
    lap = grau.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
    return float(ImageStat.Stat(lap.crop((1, 1, lap.width - 1, lap.height - 1))).var[0])


def tiere_eines_fotos(pfad, namen=None):
    """Alle Tiere eines Fotos: [{"v", "box", "seite", "sicherheit", "lang", "name", "ausschnitt", "bildgroesse"}].
    seite = kürzere Seite des Tiers in Original-Pixeln; name = Tiername aus den Tags, nur bei genau einem Tier und
    genau einem Namen (Tags haben keinen Rahmen)."""
    from PIL import Image
    bild, faktor = ft_gesichter.lade_bild(pfad)
    W, H = bild.size
    funde = [(b, s) for b, s in finde_tiere(bild) if min(b[2], b[3]) >= UNTERGRENZE]
    name = namen[0] if namen and len(namen) == 1 and len(funde) == 1 else ""
    erg = []
    for b, s in funde:
        m = max(b[2], b[3]) * 0.1
        aus = bild.crop((int(b[0] - m), int(b[1] - m), int(b[0] + b[2] + m), int(b[1] + b[3] + m)))
        aus.thumbnail((AUSSCHNITT_PX, AUSSCHNITT_PX), Image.LANCZOS)
        erg.append({"v": fingerabdruck(bild, b), "box": b, "seite": float(min(b[2], b[3]) * faktor),
                    "sicherheit": s, "lang": float(max(W, H) * faktor), "name": name, "ausschnitt": aus,
                    "bildgroesse": (W, H), "schaerfe": tier_schaerfe(bild, b)})
    return erg


def sichtbar(seite, lang, min_px=None, schaerfe=None, min_schaerfe=None):
    """Groß und scharf genug zum Anzeigen? min_px bezieht sich auf ein Foto mit 1.600 px langer Seite.
    Schritt 191: schaerfe None/negativ = nicht gemessen (Daten vor Schritt 191) - zählt als scharf genug."""
    min_px = E.TIER_MIN_PX if min_px is None else min_px
    min_schaerfe = E.TIER_MIN_SCHAERFE if min_schaerfe is None else min_schaerfe
    if schaerfe is not None and schaerfe >= 0 and schaerfe < min_schaerfe:
        return False
    return lang > 0 and seite * 1600 / lang >= min_px


# ------------------------------------------------------------------ Tiernamen aus den Tags
def namen_aus_tags(tagslist, hierarchie):
    """Tiernamen aus TagsList („Haustiere/Luna“) und HierarchicalSubject („Haustiere|Luna“), Reihenfolge wie gefunden.
    Schritt 193: der Zweig ohne Groß-/Kleinschreibung und Leerzeichen am Rand (wie ft_tags.ist_tiere_zweig).
    Schritt 199 (Code-Prüfung): auch ein verschachtelter Zweig („Tiere/Haustiere/Luna“) - über ft_tags.ist_tiere_pfad."""
    erg = []
    for liste, trenner in ((tagslist, "/"), (hierarchie, "|")):
        werte = liste if isinstance(liste, list) else ([liste] if liste not in (None, "") else [])
        for t in werte:
            teile = [x.strip() for x in str(t).split(trenner)]
            if ft_tags.ist_tiere_pfad(teile) and teile[-1] not in erg:
                erg.append(teile[-1])
    return erg


def sauberer_name(name):
    """Schritt 193: Tiername für Tags - „/“ und „|“ würden in digiKam verschachteln (aus „Luna/Mia“ würden zwei
    Namen), deshalb durch „-“ ersetzt; Leerzeichen bereinigt."""
    return " ".join(str(name).replace("/", "-").replace("|", "-").split())


def lies_tiernamen(dateien, abbruch=None, fortschritt=None, wofuer=None, was="tiere_suchen"):
    """{normcase(pfad): {"pfad", "namen": [...]}} per ExifTool, in Paketen (wie ft_gesichter.lies_rahmen)."""
    dateien = list(dateien)
    erg, z = {}, ft_zahlen.zahl
    start, uhr = time.time(), ft_zahlen.Restzeit()
    for a in range(0, len(dateien), NAMEN_PAKET):
        teil = dateien[a:a + NAMEN_PAKET]
        # Schritt 193: JSONQ - zahlenartige Tags („2023“) kommen als Text, nicht als Zahl
        args = ["-j", "-api", "StructFormat=JSONQ", "-q", "-q", "-XMP:TagsList", "-XMP-lr:HierarchicalSubject"] + teil
        res = ft_exiftool.run_exiftool(args, abbruch=abbruch) if abbruch else ft_exiftool.run_exiftool(args)
        try:
            daten = json.loads(res.stdout) if (res.stdout or "").strip() else []
        except ValueError as e:
            # Schritt 375 (externe Prüfung, wie ft_gesichter seit Schritt 200): verständliche Meldung statt JSONDecodeError
            raise RuntimeError(_er_text("unvollstaendig", fehler=e))
        for f in daten:
            p = os.path.normpath(f["SourceFile"])
            erg[os.path.normcase(p)] = {"pfad": p, "namen": namen_aus_tags(f.get("TagsList"),
                                                                           f.get("HierarchicalSubject"))}
        fertig = a + len(teil)
        if fortschritt and len(dateien) > NAMEN_PAKET:
            text = _er_text("namen_einlesen", "tiere", aufgabe=wofuer or _er_text("aufgaben", was, ersatz=was),
                            nr=z(fertig), gesamt=z(len(dateien)))
            if fertig < len(dateien):
                text += _er_text("restzeit", zeit=ft_zahlen.restzeit_text(uhr.schaetze(time.time() - start, fertig, len(dateien))))
            ft_ausgabe.melde(fortschritt, text, art="aufgabe", was=was, teil="namen_einlesen", nr=fertig,
                             gesamt=len(dateien))                  # Schritt 211: Kennung statt Text auswerten
    return erg


# ------------------------------------------------------------------ Lernsammlung
def sammlung_pfad():
    return os.path.join(daten_ordner(), "sammlung.npz")


def lade_sammlung():
    """{"v": (n,384), "name": [...], "pfad": [...], "stand": {}} - leer, wenn noch nichts gelernt."""
    p = sammlung_pfad()
    if not os.path.exists(p):
        return {"v": np.zeros((0, DIM), np.float32), "name": np.array([], dtype=str), "pfad": np.array([], dtype=str),
                "stand": {}}
    with np.load(p, allow_pickle=False) as z:
        stand = json.loads(str(z["stand"])) if "stand" in z.files else {}
        return {"v": z["v"], "name": z["name"].astype(str), "pfad": z["pfad"].astype(str), "stand": stand}


def speichere_sammlung(s):
    os.makedirs(daten_ordner(), exist_ok=True)
    tmp = ft_gesichter.tmp_name(sammlung_pfad()) + ".npz"
    np.savez_compressed(tmp, v=np.asarray(s["v"], np.float32).reshape(-1, DIM), name=np.asarray(s["name"], dtype=str),
                        pfad=np.asarray(s["pfad"], dtype=str), stand=np.array(json.dumps(s["stand"])))
    ft_gesichter.daten_ersetzen(tmp, sammlung_pfad())


def sammlung_ergaenzen(eintraege):
    """Nach dem Schreiben: [(pfad, name, v)] in die Lernsammlung aufnehmen. Schritt 193 (Code-Prüfung): ein schon
    vorhandener Eintrag desselben Tiers im selben Foto (gleicher Fingerabdruck) wird ersetzt - nach einer Korrektur
    (Luna -> Bello) stand sonst derselbe Fingerabdruck unter beiden Namen, Vorschläge wurden nie mehr „sicher“."""
    s = lade_sammlung()
    v, name, pfad, stand = list(s["v"]), list(s["name"]), list(s["pfad"]), dict(s["stand"])
    for p, n, vec in eintraege:
        schl = os.path.normcase(os.path.normpath(p))
        doppelt = [i for i in range(len(v)) if os.path.normcase(os.path.normpath(str(pfad[i]))) == schl
                   and float(np.dot(np.asarray(v[i], np.float32), np.asarray(vec, np.float32))) > 0.999]
        for i in reversed(doppelt):
            del v[i], name[i], pfad[i]
        v.append(vec); name.append(n); pfad.append(p)
        try:
            stand[os.path.normcase(os.path.normpath(p))] = round(os.path.getmtime(p), 2)
        except OSError:
            pass
    speichere_sammlung({"v": v, "name": name, "pfad": pfad, "stand": stand})


def loesche_lernsammlung():
    """Lernsammlung und alle Tier-Daten löschen -> (gelöscht, nicht gelöscht). Schritt 199: über
    ft_gesichter.loesche_ordner - auch ein liegen gebliebener „Tiere.vor_import“."""
    return ft_gesichter.loesche_ordner(daten_ordner())


def lerne_bibliothek(bibliothek, fortschritt=print, abbruch=lambda: False):
    """Lernsammlung aus Fotos der Foto-Bibliothek mit Tag „Haustiere/Name“ (nur Fotos mit genau EINEM gefundenen Tier und
    genau einem Tiernamen). Nur neue/geänderte Fotos. -> (gelesen, zu_lernen, tiere_gesamt, namen); zu_lernen None,
    wenn beim Einlesen gestoppt."""
    s = lade_sammlung()
    dateien = ft_gesichter.bilder_unter(bibliothek)          # externe Prüfung 15.12.2026: ohne .dtrash u. Ä.
    ft_ausgabe.melde(fortschritt, _er_text("lernen_start", "tiere", ordner=bibliothek),
                     art="aufgabe", was="tiere_lernen", teil="start")
    try:
        namen = lies_tiernamen(dateien, abbruch=abbruch, fortschritt=fortschritt, was="tiere_lernen")
    except ft_exiftool.ExifToolAbgebrochen:
        fortschritt(_er_text("lernen_abbruch_einlesen", "tiere"))
        return 0, None, len(s["v"]), len(set(s["name"]))
    alle = {k: r for k, r in namen.items() if len(r["namen"]) == 1}
    stand = dict(s["stand"])
    zu_tun = []
    for k, r in alle.items():
        try:
            mt = round(os.path.getmtime(r["pfad"]), 2)
        except OSError:
            continue
        if stand.get(k) != mt:
            zu_tun.append((k, r, mt))
    # Schritt 193 (Code-Prüfung): nur vergessen, was in der Bibliothek KEINEN Tiernamen mehr trägt oder nicht mehr
    # existiert. Vorher fiel alles weg, was nicht genau einen Namen hatte - auch die im Fenster gelernten Tiere aus
    # Fotos mit zwei Tieren und aus Bilderordnern außerhalb der Foto-Bibliothek.
    weg = {k for k in stand if (k in namen and not namen[k]["namen"]) or not os.path.exists(k)}

    def schluessel(p):
        return os.path.normcase(os.path.normpath(str(p)))

    def noch_im_foto(i):
        # Schritt 199 (Code-Prüfung): ein Eintrag, dessen Name nicht mehr in den Tags seines Fotos steht (im Tag-Editor
        # oder in digiKam umbenannt/entfernt), wird vergessen - auch bei Fotos mit zwei Tieren/Namen; vorher blieb der
        # alte Name gelernt und wurde weiter vorgeschlagen
        k = schluessel(s["pfad"][i])
        return k not in namen or str(s["name"][i]) in namen[k]["namen"]
    behalten = [i for i, p in enumerate(s["pfad"]) if schluessel(p) not in weg and noch_im_foto(i)]
    v, name, pfad = [s["v"][i] for i in behalten], [s["name"][i] for i in behalten], [s["pfad"][i] for i in behalten]
    for k in weg:
        stand.pop(k, None)
    start, uhr, z, gelesen = time.time(), ft_zahlen.Restzeit(), ft_zahlen.zahl, 0
    for nr, (k, r, mt) in enumerate(zu_tun, 1):
        start += E.pause_abwarten()                           # Schritt 486: ❚❚ Pause
        if abbruch():
            fortschritt(_er_text("lernen_abbruch"))
            break
        gelesen = nr
        try:
            neu = [t for t in tiere_eines_fotos(r["pfad"], r["namen"]) if t["name"]]
            if neu:                                    # alte Einträge dieses Fotos nur ersetzen, wenn es etwas gibt
                for i in reversed([i for i, p in enumerate(pfad) if schluessel(p) == k]):
                    del v[i], name[i], pfad[i]
                for t in neu:
                    v.append(t["v"]); name.append(t["name"]); pfad.append(r["pfad"])
            stand[k] = mt
        except Exception as e:
            ft_ausgabe.melde(fortschritt, _er_text("nicht_lesbar", "tiere", pfad=r["pfad"], fehler=e), stufe="warnung")
        if nr % 50 == 0 or nr == len(zu_tun):
            text = _er_text("lernen_fortschritt", "tiere", nr=z(nr), gesamt=z(len(zu_tun)))
            if nr < len(zu_tun):
                text += _er_text("restzeit", zeit=ft_zahlen.restzeit_text(uhr.schaetze(time.time() - start, nr, len(zu_tun))))
            ft_ausgabe.melde(fortschritt, text, art="aufgabe", was="tiere_lernen", teil=None, nr=nr,
                             gesamt=len(zu_tun))
        if nr % 500 == 0 and nr < len(zu_tun):         # Schritt 413: wie bei den Gesichtern (Absturz, Stromausfall)
            ft_gesichter.zwischenspeichern(
                lambda: speichere_sammlung({"v": v, "name": name, "pfad": pfad, "stand": stand}))
    speichere_sammlung({"v": v, "name": name, "pfad": pfad, "stand": stand})
    return gelesen, len(zu_tun), len(v), len(set(name))


# ------------------------------------------------------------------ Tiere je Ordner
def hat_daten(ordner=None):
    """Wurde dieser Bilderordner schon nach Tieren durchsucht? (nur Dateiprüfung)"""
    return bool(ordner) and os.path.exists(os.path.join(daten_ordner(), "ordner_" + ft_gesichter.ordner_kennung(ordner),
                                                        "index.json"))


class TierDaten(ft_gesichter.OrdnerDaten):
    """Tiere eines Bilderordners samt Entscheidungen (wie die Gesichter; Felder je Tier: rel, v, box, seite,
    sicherheit, lang, name, groesse)."""
    WAS = "Tiere"
    KENNUNG = "tiere"                     # Schritt 211: Schlüssel für die Kennung der Fortschrittszeilen
    NAMEN_QUELLE = "Tiernamen"            # Schritt 193: nicht „Namen aus digiKam“
    NAMEN_ABBRUCH = "Tiernamen"
    AUSSCHNITT_RAND = 0.1                 # Schritt 551: wie in tiere_eines_fotos

    def __init__(self, ordner):                        # wie OrdnerDaten, nur eigener Datenordner
        self.ordner = os.path.normpath(ordner)
        self.pfad = os.path.join(daten_ordner(), "ordner_" + ft_gesichter.ordner_kennung(ordner))
        self.bilder = os.path.join(self.pfad, "bilder")
        os.makedirs(self.bilder, exist_ok=True)
        self.index_datei = os.path.join(self.pfad, "index.json")
        self.daten_datei = os.path.join(self.pfad, "tiere.npz")
        self.entsch_datei = os.path.join(self.pfad, "entscheidungen.json")
        self.lade()

    def lies_namen(self, dateien, abbruch, fortschritt):
        return lies_tiernamen(dateien, abbruch=abbruch, fortschritt=fortschritt, was=f"{self.KENNUNG}_suchen")

    def lade(self):
        idx = ft_gesichter._lies_json(self.index_datei)
        self.fotos = idx.get("fotos", {})
        self.naechste_id = idx.get("naechste_id", 0)
        self.g = {}
        if os.path.exists(self.daten_datei):
            with np.load(self.daten_datei, allow_pickle=False) as z:
                ids, rel, v, box = z["id"], z["rel"], z["v"], z["box"]
                info, name, groesse = z["info"], z["name"], z["groesse"]
            for k, i in enumerate(ids):
                self.g[int(i)] = {"rel": str(rel[k]), "v": v[k], "box": box[k], "seite": float(info[k][0]),
                                  "sicherheit": float(info[k][1]), "lang": float(info[k][2]), "name": str(name[k]),
                                  "groesse": (int(groesse[k][0]), int(groesse[k][1])),
                                  "schaerfe": float(info[k][3]) if info.shape[1] > 3 else -1.0}
        if idx.get("version", 1) < DATEN_VERSION:
            # Schritt 191: ohne gemessene Schärfe - jedes Foto beim nächsten Suchen neu untersuchen (Entscheidungen
            # gehen dabei über die Rahmenposition auf die neuen Funde über). Schritt 199: schreibe_namen lässt
            # mtime None stehen - sonst galten die Fotos nach dem Schreiben als aktuell und behielten die alten Funde
            for f in (self.fotos.values() if isinstance(self.fotos, dict) else []):
                if isinstance(f, dict):
                    f["mtime"] = None
        self.bereinige_geladenes()                     # Schritt 255: wie bei den Gesichtern
        self.lade_entscheidungen()

    def speichere(self):
        ids = sorted(self.g)
        tmp = ft_gesichter.tmp_name(self.daten_datei) + ".npz"
        np.savez_compressed(
            tmp, id=np.array(ids, dtype=np.int64),
            v=np.array([self.g[i]["v"] for i in ids], np.float32).reshape(-1, DIM),
            rel=np.array([self.g[i]["rel"] for i in ids], dtype=str),
            box=np.array([self.g[i]["box"] for i in ids], np.float32).reshape(-1, 4),
            info=np.array([(self.g[i]["seite"], self.g[i]["sicherheit"], self.g[i]["lang"],
                            self.g[i].get("schaerfe", -1.0)) for i in ids], np.float32).reshape(-1, 4),
            name=np.array([self.g[i]["name"] for i in ids], dtype=str),
            groesse=np.array([self.g[i]["groesse"] for i in ids], np.int32).reshape(-1, 2))
        ft_gesichter.daten_ersetzen(tmp, self.daten_datei)
        self._json(self.index_datei, {"version": DATEN_VERSION, "fotos": self.fotos, "naechste_id": self.naechste_id})
        self.speichere_entscheidungen()

    def foto_aufnehmen(self, pfad, namen=None):
        """Ein Foto (neu) untersuchen; Entscheidungen alter Tiere gehen auf die neuen über (Rahmen überlappt)."""
        rel = os.path.relpath(pfad, self.ordner)
        alte = {i: self.g[i] for i in self.fotos.get(rel, {}).get("ids", []) if i in self.g}
        neue_ids = []
        tag_namen = (namen or {}).get("namen")
        for t in tiere_eines_fotos(pfad, tag_namen):
            i = self.naechste_id
            self.naechste_id += 1
            t["ausschnitt"].save(self.ausschnitt_pfad(i), quality=88)
            self.g[i] = {"rel": rel, "v": t["v"], "box": t["box"], "seite": t["seite"], "sicherheit": t["sicherheit"],
                         "lang": t["lang"], "name": t["name"], "groesse": t["bildgroesse"],
                         "schaerfe": t.get("schaerfe", -1.0)}
            neue_ids.append(i)
        # Schritt 199 (Code-Prüfung): zuerst die alten Funde MIT Namen bzw. bestätigtem Namen - sie gewinnen, wenn mehrere
        # alte Funde (z. B. Kopf und ganzer Hund) auf denselben neuen fallen
        def rang(item):
            a, ta = item
            e = self.entsch.get(a) or {}
            return 0 if e.get("a") == "name" else (1 if ta.get("name") else 2)
        for a, ta in sorted(alte.items(), key=rang):
            ziel = max(neue_ids, key=lambda j: ft_gesichter.iou(ta["box"], self.g[j]["box"]), default=None)
            passt = ziel is not None and ft_gesichter.iou(ta["box"], self.g[ziel]["box"]) > 0.4
            e = self.entsch.pop(a, None)
            if ziel is not None and not passt and e is not None and e["a"] == "name":
                # Schritt 199: ein bestätigter, noch nicht geschriebener Name geht auch auf einen Fund über, in dem der
                # alte Rahmen fast ganz liegt (Kopf im ganzen Hund nach dem Zusammenlegen der Doppelfunde) - vorher
                # wurde er still verworfen
                passt = _innen_anteil(ta["box"], self.g[ziel]["box"]) > INNEN_GRENZE
            # Schritt 193 (Code-Prüfung): auch den schon GESCHRIEBENEN Namen übernehmen, solange er noch in den Tags
            # steht - aus den Tags allein kommt er nur bei genau einem Tier im Foto (Tags haben keinen Rahmen); nach
            # der Umstellung auf Datenversion 2 oder einem KI-Lauf waren sonst erledigte Tiere wieder offen
            if passt and ta.get("name") and not self.g[ziel]["name"] and \
                    (tag_namen is None or ta["name"] in tag_namen):
                self.g[ziel]["name"] = ta["name"]
            if e is not None and passt and ziel not in self.entsch:
                # Schritt 199: nie eine schon übertragene Entscheidung überschreiben, und ein benannter Fund bekommt
                # kein „kein Tier“/„ignoriert“ eines ANDEREN (z. B. verworfenen doppelten) Funds
                fremd = e["a"] != "name" and self.g[ziel]["name"] and ta.get("name") != self.g[ziel]["name"]
                if not fremd and not (e["a"] == "name" and self.g[ziel]["name"] == e.get("n")):
                    self.entsch[ziel] = e
            self.g.pop(a, None)
            try:
                self.ausschnitt_entfernen(a)
            except OSError:
                pass
        self.fotos[rel] = {"mtime": round(os.path.getmtime(pfad), 2), "ids": neue_ids}


def _innen_anteil(a, b):
    """Schritt 199: welcher Anteil des Rahmens a (x, y, w, h) liegt in b?"""
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    schnitt = max(0.0, float(x2 - x1)) * max(0.0, float(y2 - y1))
    return schnitt / (float(a[2]) * float(a[3]) + 1e-6)


# ------------------------------------------------------------------ Vorschläge und Gruppen
class TierVorschlaege(ft_gesichter.Vorschlaege):
    """Vorschläge/Gruppen/Entscheidungen über den Tieren eines Ordners (Regeln wie bei den Gesichtern, eigene
    Grenzen; „ein Name je Foto“ gilt auch hier)."""
    ART = "tiere"                      # Schritt 215: eigene Texte (Gruppentitel „Kein Tier“, Rückgängig)
    PRUEF = ABSTAND                    # Schritt 193: „Prüfen“ mit dem Tier-Abstand (nicht 0,08 der Gesichter)
    DOPPELT = DOPPELT_ABSTAND          # Schritt 194: kein Ersatzname, wenn ein vergebener Name viel ähnlicher ist

    def __init__(self, od, sammlung=None):
        self.od = od
        s = sammlung or lade_sammlung()
        self.G, self.gnamen = np.asarray(s["v"], np.float32).reshape(-1, DIM), np.asarray(s["name"], dtype=str)
        gpfade = {}
        for j, p in enumerate(s["pfad"]):
            gpfade.setdefault(os.path.normcase(os.path.normpath(str(p))), []).append(j)
        self.ids = sorted(od.g)
        self.pos = {i: k for k, i in enumerate(self.ids)}
        self.v = np.array([od.g[i]["v"] for i in self.ids], np.float32).reshape(-1, DIM)
        self.foto = np.array([od.g[i]["rel"] for i in self.ids], dtype=str)
        self.vorh = np.array([od.g[i]["name"] for i in self.ids], dtype=str)
        self.selbes = [gpfade.get(os.path.normcase(od.voll(od.g[i]["rel"])), []) for i in self.ids]
        self.einstellen()

    def einstellen(self):
        self.sicher, self.unsicher = VORSCHLAG_STUFEN[int(E.TIER_VORSCHLAEGE)]
        self.gruppe_grenze = GRUPPEN_STUFEN[int(E.TIER_GRUPPIERUNG)]
        self.sichtbar = np.array([sichtbar(self.od.g[i]["seite"], self.od.g[i]["lang"],
                                           schaerfe=self.od.g[i].get("schaerfe")) for i in self.ids], bool)
        self._stand = None                             # Schritt 579: andere Grenzen - alles neu
        self.berechne()

    def stufe(self, k):
        if self.s1[k] >= self.sicher and self.s1[k] - self.s2[k] >= ABSTAND:
            return "hoch"
        return "mittel" if self.s1[k] >= self.unsicher else "keine"

    def tiere(self):
        return self.personen()


# ------------------------------------------------------------------ Schreiben (Schritt 187)
def schreibe_namen(od, vs, fortschritt=print, abbruch=lambda: E.ABBRUCH_ANGEFORDERT):
    """Alle bestätigten Tiernamen eines Ordners in die Fotos schreiben - nur Tags „Haustiere/Name“, kein Rahmen
    (Nutzerentscheid 28.11.2026). Immer mit Lauf-Sicherung (Art „Tiere zuordnen“, rückgängig unter „Sicherungen“),
    wie ft_gesichter.schreibe_namen. -> (ok, fehler)"""
    nach_foto = collections.defaultdict(list)
    for i in vs.zu_schreiben():
        nach_foto[od.g[i]["rel"]].append(i)
    if not nach_foto:
        return 0, 0
    ft_sicherung.starte_lauf_sicherung(ft_sicherung.MODELL_TIERE, schreibt_immer=True, art=ft_sicherung.ART_TIERE)
    ft_gesichter.PROTOKOLL_MERKER = {}                 # Schritt 493: Protokoll nur einmal laden
    ok = fehler = 0
    gelernt = []
    z = ft_zahlen.zahl
    try:
        for nr, (rel, ids) in enumerate(sorted(nach_foto.items()), 1):
            E.pause_abwarten()                                 # Schritt 547
            if abbruch():
                fortschritt(_er_text("schreiben_gestoppt", ok=_er_text("fotos", anzahl=ok),
                                     rest=_er_text("schreiben_gestoppt_rest", anzahl=len(nach_foto) - nr + 1)))
                break
            pfad = od.voll(rel)
            stand = {"gesichert": False, "schreibt": False}
            try:
                # Schritt 199 (Code-Prüfung): Namen der ÜBRIGEN Tiere im Foto - eine Korrektur entfernt einen alten Namen
                # nur, wenn ihn kein anderes Tier im Foto mehr trägt
                bleiben = {od.g[j]["name"] for j in od.fotos.get(rel, {}).get("ids", [])
                           if j not in ids and j in od.g and od.g[j]["name"]}
                _schreibe_foto(pfad, [(od.g[i], sauberer_name(od.entsch[i]["n"])) for i in ids], stand, bleiben)
                for i in ids:
                    od.g[i]["name"] = sauberer_name(od.entsch.pop(i)["n"])
                    gelernt.append((pfad, od.g[i]["name"], od.g[i]["v"]))
                if od.fotos[rel].get("mtime") is not None:     # Schritt 199: „neu untersuchen“ bleibt stehen
                    od.fotos[rel]["mtime"] = round(os.path.getmtime(pfad), 2)
                ok += 1
                ft_ausgabe.melde(fortschritt, ft_sprache.text("erkennung", "schreibzeile", "tiernamen", nr=z(nr),
                                 gesamt=z(len(nach_foto)), pfad=rel, namen=", ".join(od.g[i]["name"] for i in ids)),
                                 art="bild", nr=nr, gesamt=len(nach_foto))
            except Exception as e:
                fehler += 1
                if stand["gesichert"] and not stand["schreibt"] and ft_sicherung.LAUF:
                    ft_sicherung.verwirf_lauf_sicherung(pfad)
                ft_ausgabe.melde(fortschritt, ft_sprache.text("erkennung", "schreibzeile", "fehler", nr=z(nr),
                                 gesamt=z(len(nach_foto)), pfad=rel, fehler=e),
                                 art="bild", nr=nr, gesamt=len(nach_foto), stufe="fehler")
                if isinstance(e, ft_sicherung.SicherungPlatzFehlt):      # Schritt 393: die übrigen gar nicht versuchen
                    fehler += len(nach_foto) - nr
                    break
    finally:
        ft_gesichter.PROTOKOLL_MERKER = None
        ft_sicherung.beende_lauf_sicherung()
        od.rueck = []
        od.speichere()
        if gelernt:
            sammlung_ergaenzen(gelernt)
    return ok, fehler


def _schreibe_foto(pfad, neu, stand=None, bleiben=()):
    """neu = [(tier, name)]: Tag „Haustiere/Name“ (TagsList, LastKeywordXMP), „Haustiere|Name“ (HierarchicalSubject,
    CatalogSets) und der Name in Subject/Keywords. Hatte das Tier schon einen anderen Namen (Korrektur), fällt der
    alte weg - außer ein anderes Tier im Foto trägt ihn noch (bleiben). stand wie bei ft_gesichter._schreibe_foto
    (Fehlerbehandlung der Sicherung)."""
    stand = {} if stand is None else stand
    # Schritt 193 (Code-Prüfung): JSONQ - zahlenartige Schlagwörter („24.10“, „true“) kommen als Text; vorher wurden
    # sie als Zahl gelesen und beim Neuschreiben still verändert („24.1“, „True“)
    res = ft_exiftool.run_exiftool(["-j", "-api", "StructFormat=JSONQ", "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
                                    "-XMP-microsoft:LastKeywordXMP", "-XMP-mediapro:CatalogSets", "-XMP:Subject",
                                    "-IPTC:Keywords", ft_exiftool.IPTC_ANGABE, pfad])
    try:
        meta = ft_exiftool.iptc_texte_lesen(json.loads(res.stdout)[0])          # Schritt 568
    except (ValueError, IndexError, TypeError) as e:     # Schritt 375 (externe Prüfung): leere/abgeschnittene Antwort
        raise RuntimeError(_er_text("unvollstaendig", fehler=e))

    def liste_von(feld):
        w = meta.get(feld)
        return [str(x) for x in (w if isinstance(w, list) else ([w] if w not in (None, "") else []))]
    vorher = namen_aus_tags(meta.get("TagsList"), meta.get("HierarchicalSubject"))
    neue = list(dict.fromkeys(n for _, n in neu))
    weg = {t["name"] for t, n in neu if t.get("name") and t["name"] != n and t["name"] not in neue
           and t["name"] not in set(bleiben)}
    dazu = [n for n in neue if n not in vorher]
    # Schritt 199: Elterntag normalisiert („ Tiere / Haustiere “ -> „Tiere/Haustiere“), leer -> „Haustiere“
    wurzel = "/".join(x.strip() for x in str(E.TIERE_ELTERNTAG or "").replace("|", "/").split("/") if x.strip()) \
        or "Haustiere"
    # Schritt 199 (Code-Prüfung): denselben Namen tragen evtl. auch Personen („Personen/Max“) oder andere Zweige -
    # dann bleibt er in Subject/Keywords (vorher nahm eine Korrektur des Hundes „Max“ der Person das Schlagwort)
    fremd = {p.split(tr)[-1].strip() for f, tr in (("TagsList", "/"), ("HierarchicalSubject", "|"))
             for p in liste_von(f) if not ft_tags.ist_tiere_pfad([x.strip() for x in p.split(tr)])}
    weg_flach = weg - fremd
    # Schritt 449: auch was nur in IPTC steht - sonst fehlte es in den neu angelegten XMP-Feldern (digiKam, Windows)
    alle_schlagwoerter = ft_tags.schlagwoerter_aus(liste_von("Subject"), liste_von("Keywords"))

    def pfade(feld, trenner):
        # Schritt 193: vorhandener Zweig ohne Groß-/Kleinschreibung erkannt (vorhandene Schreibweise bleibt), ein
        # Elterntag mit „/“ in den „|“-Feldern umgesetzt
        w = wurzel.replace("/", trenner)
        praefix = (w + trenner).lower()
        w = next((p[:len(w)] for p in liste_von(feld) if p.lower().startswith(praefix)), w)   # Schreibweise behalten
        vorhanden = liste_von(feld)
        if not vorhanden:
            # Schritt 199 (Code-Prüfung): fehlt das Feld, mit den vorhandenen Schlagwörtern anlegen - digiKam liest die
            # TagsList zuerst; stand dort NUR der Tiername, zeigte es die übrigen Tags des Fotos nicht mehr
            vorhanden = [t for t in alle_schlagwoerter if t not in weg and t not in neue]
        alt = [p for p in vorhanden if not (p.lower().startswith(praefix)
                                            and p.split(trenner)[-1].strip() in weg)]
        schon = {x.lower() for x in alt}
        return alt + [f"{w}{trenner}{n}" for n in neue if f"{w}{trenner}{n}".lower() not in schon]
    # externe Prüfung 15.12.2026: ohne Groß-/Kleinschreibung („luna“ im Foto -> kein zweites „Luna“)
    subj_klein = {x.lower() for x in alle_schlagwoerter}
    subject = [t for t in alle_schlagwoerter if t not in weg_flach] + [n for n in neue if n.lower() not in subj_klein]
    args = ["-m", "-charset", "iptc=UTF8", "-codedcharacterset=utf8"]
    if not (E.SICHERUNG_ERSTELLEN and not E.SICHERUNG_ORDNER):
        args.append("-overwrite_original")
    args.insert(0, "-P")              # Schritt 286 (Nutzer 07.12.2026): Dateidatum NIE ändern - keine Option mehr
    args += ft_exiftool.listen_args("XMP:TagsList", pfade("TagsList", "/"))
    args += ft_exiftool.listen_args("XMP-lr:HierarchicalSubject", pfade("HierarchicalSubject", "|"))
    args += ft_exiftool.listen_args("XMP-microsoft:LastKeywordXMP", pfade("LastKeywordXMP", "/"))
    args += ft_exiftool.listen_args("XMP-mediapro:CatalogSets", pfade("CatalogSets", "|"))
    args += ft_exiftool.listen_args("XMP:Subject", subject)
    if ft_exiftool.iptc_moeglich(pfad):
        kw_klein = {x.lower() for x in liste_von("Keywords")}
        kw = [t for t in liste_von("Keywords") if t not in weg_flach] + [n for n in neue if n.lower() not in kw_klein]
        args += ft_exiftool.listen_args("IPTC:Keywords", ft_exiftool.iptc_liste(kw))
    # Schritt 193 (Code-Prüfung): KEIN Fotiqueta-Marker (wie der Tag-Editor) - in Ordnern ohne Vorgeschichte galten
    # sonst beim nächsten Lauf alle eigenen Tags des Fotos als frühere KI-Tags und wurden ersetzt
    if E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER:
        if ft_sicherung.LAUF is None:                  # nie still ohne die versprochene Sicherung schreiben
            raise RuntimeError(_er_text("lauf_sicherung"))
        p, schl, eintrag = ft_gesichter._protokoll_fuer(pfad)
        ft_sicherung.sichere_fuer_lauf(pfad, eintrag, p, schl)
        stand["gesichert"] = True
    args.append(pfad)
    stand["schreibt"] = True
    ft_exiftool.schreibe_mit_exiftool(args, pfad)
    return dazu, sorted(weg)
