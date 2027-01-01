"""Fotiqueta: Gesichtserkennung (seit Schritt 71) - alles lokal, ohne Grafikkarte.

Modelle (Ordner „modelle“ neben dem Programm): YuNet findet Gesichter (MIT), SFace berechnet je Gesicht einen
„Fingerabdruck“ aus 128 Zahlen (Apache 2.0); beide laufen über onnxruntime auf dem Prozessor (~0,3 s je Foto).

Lernsammlung (%APPDATA%\\Fotiqueta\\Gesichter\\sammlung.npz): Fingerabdrücke aller in digiKam (oder hier)
benannten Gesichter der Foto-Bibliothek (E.FOTO_BIBLIOTHEK). Biometrische Daten - verlassen den Rechner nie,
löschbar über loesche_lernsammlung(). Wächst mit jedem geschriebenen Namen.

Gesichter je Ordner (%APPDATA%\\Fotiqueta\\Gesichter\\ordner_<kennung>\\): alle gefundenen Gesichter ab 40 px
(Fingerabdruck, Rahmen, Breite, Schärfe, Name laut digiKam), Ausschnitte für die Anzeige und die Entscheidungen des
Fensters „Gesichter“ (Name bestätigt, später, ignoriert, kein Gesicht). Gefiltert wird erst beim Anzeigen.

Schreiben (schreibe_namen): wie digiKam - Gesichtsbereich (XMP-mwg-rs RegionInfo und XMP-MP RegionInfoMP),
Personen-Tag „Personen/Name“ (TagsList, LastKeywordXMP), „Personen|Name“ (HierarchicalSubject, CatalogSets) und der
Name in Subject/Keywords. Mit Lauf-Sicherung (Reiter „Sicherungen“: rückgängig). Bei gedrehten Fotos beziehen sich
die Rahmen - wie bei digiKam - auf das UNgedrehte Bild.
"""
import collections
import hashlib
import io
import json
import os
import re
import sys
import threading
import time

import numpy as np

import ft_einstellungen as E
import ft_exiftool
import ft_protokoll
import ft_sicherung
import ft_tags
import ft_zahlen
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung
import ft_sprache                      # Schritt 215: Gruppentitel und Rückgängig-Texte (sprachen\<kürzel>\gesichter.json)

# Schritt 247 (externe Prüfung): Lauf und offenes Fenster speichern die Entscheidungen eines Ordners abgleichend -
# nie beide zugleich (gilt auch für ft_tiere, dessen Daten-Klasse hiervon erbt)
_ENTSCH_SPERRE = threading.RLock()

YUNET_DATEI = "face_detection_yunet_2023mar.onnx"
SFACE_DATEI = "face_recognition_sface_2021dec.onnx"
EINGABE = 640                     # feste Eingabegröße von YuNet 2023mar
FUND_GRENZE = 0.6                 # YuNet: ab hier überhaupt ein Fund
GESICHT_SICHERHEIT = 0.8          # erst ab hier ein Gesicht (kein benanntes Gesicht des Nutzers lag darunter)
NMS_GRENZE = 0.3
SUCH_SEITE = 1600                 # ganzes Bild auf diese Länge, in Kacheln à 640 durchsuchen
UNTERGRENZE_PX = 40               # kleiner wird gar nicht gespeichert (SFace erkennt darunter kaum etwas)
AUSSCHNITT_PX = 170               # gespeicherte Ausschnitte für die Anzeige
GROSS_PX = 240                    # Schritt 551: für die Bildgröße „Groß“ - erst beim ersten Anzeigen aus dem Foto geschnitten
ABSTAND = 0.05                    # sicherer Vorschlag braucht so viel Abstand zur zweitähnlichsten Person
PRUEF_ABSTAND = 0.08              # vorhandener Name: andere Person so viel ähnlicher -> „Prüfen“
VORSCHLAG_STUFEN = {-2: (0.70, 0.55), -1: (0.65, 0.50), 0: (0.60, 0.45), 1: (0.55, 0.42), 2: (0.50, 0.40)}
GRUPPEN_STUFEN = {-2: 0.60, -1: 0.55, 0: 0.50, 1: 0.45, 2: 0.40}
DATEN_VERSION = 1
ZIEL = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
                 [41.5493, 92.3655], [70.7299, 92.2041]], dtype=np.float64)   # ArcFace-Ziel der 5 Merkmale

_sitzungen = {}
_sperre = threading.Lock()


# ------------------------------------------------------------------ Pfade und Modelle
def _er_text(*pfad, **werte):
    """Schritt 227 (Regel 8): Fortschritt und Meldungen der Erkennung (sprachen\\<sprache>\\erkennung.json)."""
    return ft_sprache.text("erkennung", *pfad, **werte)


def programm_ordner():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def modell_pfad(datei):
    return os.path.join(programm_ordner(), "modelle", datei)


def verfuegbar():
    """(True, '') oder (False, Grund) - Modelle und onnxruntime vorhanden?"""
    for d in (YUNET_DATEI, SFACE_DATEI):
        if not os.path.isfile(modell_pfad(d)):
            return False, _er_text("modell_fehlt", datei=d)
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False, _er_text("onnx")
    return True, ""


def daten_ordner():
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Fotiqueta", "Gesichter")


def _sitzung(datei):
    with _sperre:
        if datei not in _sitzungen:
            import onnxruntime as ort
            so = ort.SessionOptions()
            so.log_severity_level = 3
            _sitzungen[datei] = ort.InferenceSession(modell_pfad(datei), so, providers=["CPUExecutionProvider"])
        return _sitzungen[datei]


# ------------------------------------------------------------------ Bild laden
def lade_bild(pfad, voll=False):
    """Foto wie angezeigt (EXIF-Drehung angewendet), RGB; dazu der Faktor zur Originalauflösung.
    Schritt 545: voll = immer die ganze Auflösung (Zoom in der Großansicht)."""
    from PIL import Image, ImageOps
    with Image.open(pfad) as roh:                     # Schritt 120: Datei sofort wieder freigeben (Windows/OneDrive)
        original = max(roh.size)
        if roh.format == "JPEG" and not voll:
            roh.draft("RGB", (2400, 2400))
        bild = ImageOps.exif_transpose(roh).convert("RGB")      # eigenes, vollständig geladenes Bild
    return bild, original / max(bild.size)


def schneide_gross(foto, box, groesse, ziel, rand=0.3):
    """Schritt 551 (Nutzer 30.12.2026: „das neue ‚groß‘ wird entsprechend größer“): den Ausschnitt in GROSS_PX aus dem Foto nach
    `ziel` schreiben (wie beim Suchen: Rahmen + rand). False, wenn das nicht geht - dann bleibt der kleine Ausschnitt: Foto
    unlesbar, inzwischen anders zugeschnitten oder nur in der Cloud (Lesen würde es herunterladen)."""
    from PIL import Image
    try:
        if getattr(os.stat(foto), "st_file_attributes", 0) & (0x00400000 | 0x00040000 | 0x00001000):
            return False
        # Schritt 554 (Code-Prüfung): erst ganz einlesen - blieb ein großes Foto beim Zerlegen offen, konnte ExifTool es unter
        # Windows so lange nicht ersetzen („In Fotos schreiben“ gleich nach dem Umschalten auf „Groß“)
        with open(foto, "rb") as f:
            daten = f.read()
        b, faktor = lade_bild(io.BytesIO(daten))
        gw, gh = groesse
        if not gw or not gh or abs(b.width * gh - b.height * gw) > 0.02 * b.width * gh:
            return False
        for versuch in range(2):
            f = b.width / gw
            x, y, w, h = (float(v) * f for v in box)
            m = max(w, h) * rand
            aus = b.crop((int(x - m), int(y - m), int(x + w + m), int(y + h + m)))
            if versuch or max(aus.size) >= GROSS_PX or faktor <= 1.01:
                break
            b = lade_bild(io.BytesIO(daten), voll=True)[0]             # kleines Gesicht: aus der vollen Auflösung
        aus.thumbnail((GROSS_PX, GROSS_PX), Image.LANCZOS)
        aus.save(ziel + ".tmp", "JPEG", quality=88)
        ft_zahlen.ersetze_sicher(ziel + ".tmp", ziel)
        return True
    except (OSError, ValueError, MemoryError):
        return False


# ------------------------------------------------------------------ YuNet
def _nms(boxen, scores):
    if not len(boxen):
        return []
    x1, y1 = boxen[:, 0], boxen[:, 1]
    x2, y2 = x1 + boxen[:, 2], y1 + boxen[:, 3]
    flaeche = boxen[:, 2] * boxen[:, 3]
    reihe = scores.argsort()[::-1]
    behalten = []
    while len(reihe):
        i = reihe[0]
        behalten.append(i)
        xx1 = np.maximum(x1[i], x1[reihe[1:]]); yy1 = np.maximum(y1[i], y1[reihe[1:]])
        xx2 = np.minimum(x2[i], x2[reihe[1:]]); yy2 = np.minimum(y2[i], y2[reihe[1:]])
        schnitt = np.clip(xx2 - xx1, 0, None) * np.clip(yy2 - yy1, 0, None)
        iou_w = schnitt / (flaeche[i] + flaeche[reihe[1:]] - schnitt + 1e-9)
        innen = schnitt / (np.minimum(flaeche[i], flaeche[reihe[1:]]) + 1e-9)
        reihe = reihe[1:][(iou_w <= NMS_GRENZE) & (innen <= 0.6)]
    return behalten


def _yunet_640(bild):
    sess = _sitzung(YUNET_DATEI)
    leinwand = np.zeros((EINGABE, EINGABE, 3), dtype=np.float32)
    a = np.asarray(bild, dtype=np.float32)
    leinwand[:a.shape[0], :a.shape[1]] = a[:, :, ::-1]
    aus = dict(zip([o.name for o in sess.get_outputs()],
                   sess.run(None, {"input": leinwand.transpose(2, 0, 1)[None]})))
    boxen, scores, punkte = [], [], []
    for s in (8, 16, 32):
        n = EINGABE // s
        idx = np.arange(n * n)
        r, c = (idx // n).astype(np.float32), (idx % n).astype(np.float32)
        sc = np.sqrt(np.clip(aus[f"cls_{s}"][0, :, 0], 0, 1) * np.clip(aus[f"obj_{s}"][0, :, 0], 0, 1))
        ok = sc >= FUND_GRENZE
        if not ok.any():
            continue
        bb = aus[f"bbox_{s}"][0][ok]; kp = aus[f"kps_{s}"][0][ok]; rr, cc = r[ok], c[ok]
        cx, cy = (cc + bb[:, 0]) * s, (rr + bb[:, 1]) * s
        w, h = np.exp(bb[:, 2]) * s, np.exp(bb[:, 3]) * s
        boxen.append(np.stack([cx - w / 2, cy - h / 2, w, h], 1))
        p = np.empty((len(cc), 5, 2), dtype=np.float32)
        for k in range(5):
            p[:, k, 0] = (kp[:, 2 * k] + cc) * s
            p[:, k, 1] = (kp[:, 2 * k + 1] + rr) * s
        punkte.append(p); scores.append(sc[ok])
    if not boxen:
        return []
    boxen, scores, punkte = np.concatenate(boxen), np.concatenate(scores), np.concatenate(punkte)
    return [(boxen[i], float(scores[i]), punkte[i]) for i in _nms(boxen, scores)]


def finde_gesichter(bild):
    """Alle Gesichter: einmal verkleinert (große) + Kacheln à 640 (kleine). [(box[x,y,w,h], sicherheit, punkte)]."""
    from PIL import Image
    W, H = bild.size
    funde = []
    f = EINGABE / max(W, H)
    klein = bild.resize((max(1, round(W * f)), max(1, round(H * f))), Image.BILINEAR)
    for b, sc, p in _yunet_640(klein):
        funde.append((b / f, sc, p / f))
    g = min(1.0, SUCH_SEITE / max(W, H))
    if max(W, H) * g > EINGABE * 1.2:
        gross = bild.resize((round(W * g), round(H * g)), Image.BILINEAR) if g < 1 else bild
        GW, GH = gross.size
        schritt = EINGABE - 160
        xs = sorted(set(list(range(0, max(1, GW - EINGABE), schritt)) + [max(0, GW - EINGABE)]))
        ys = sorted(set(list(range(0, max(1, GH - EINGABE), schritt)) + [max(0, GH - EINGABE)]))
        for y0 in ys:
            for x0 in xs:
                for b, sc, p in _yunet_640(gross.crop((x0, y0, min(GW, x0 + EINGABE), min(GH, y0 + EINGABE)))):
                    b = b.copy(); b[0] += x0; b[1] += y0
                    p = p.copy(); p[:, 0] += x0; p[:, 1] += y0
                    funde.append((b / g, sc, p / g))
    if not funde:
        return []
    boxen = np.array([x[0] for x in funde]); scores = np.array([x[1] for x in funde])
    return [funde[i] for i in _nms(boxen, scores)]


# ------------------------------------------------------------------ Ausrichten, Fingerabdruck, Schärfe
def _aehnlichkeit(src, dst):
    n = len(src)
    ms, md = src.mean(0), dst.mean(0)
    sc, dc = src - ms, dst - md
    U, S, Vt = np.linalg.svd(dc.T @ sc / n)
    d = np.sign(np.linalg.det(U @ Vt)) or 1.0
    D = np.diag([1.0, d])
    R = U @ D @ Vt
    skala = np.trace(np.diag(S) @ D) / ((sc ** 2).sum() / n)
    return np.hstack([skala * R, (md - skala * R @ ms)[:, None]])


def ausrichten(bild, punkte):
    from PIL import Image
    with np.errstate(all="ignore"):
        M = _aehnlichkeit(np.asarray(punkte, dtype=np.float64), ZIEL)
    if not np.isfinite(M).all():                       # externe Prüfung 15.12.2026: alle Punkte an einer Stelle
        raise ValueError("Merkmalspunkte entartet")
    A, t = M[:, :2], M[:, 2]
    Ai = np.linalg.inv(A); ti = -Ai @ t
    return bild.transform((112, 112), Image.AFFINE, data=(Ai[0, 0], Ai[0, 1], ti[0], Ai[1, 0], Ai[1, 1], ti[1]),
                          resample=Image.BILINEAR)


def fingerabdruck(gesicht):
    a = np.asarray(gesicht, dtype=np.float32).transpose(2, 0, 1)[None]
    v = _sitzung(SFACE_DATEI).run(None, {"data": a})[0][0]
    return (v / (np.linalg.norm(v) + 1e-9)).astype(np.float32)


def gesicht_schaerfe(gesicht):
    """Laplace-Varianz der Gesichtsmitte im 112-px-Ausschnitt (andere Skala als die Schärfe des ganzen Fotos)."""
    from PIL import ImageFilter, ImageStat
    grau = gesicht.convert("L").crop((20, 24, 92, 104))
    lap = grau.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
    return ImageStat.Stat(lap.crop((1, 1, lap.width - 1, lap.height - 1))).var[0]


def mindestbreite(lange_seite, min_px=None):
    """E.GESICHT_MIN_PX für Fotos ab 1.600 px; kleinere Bilder anteilig, nie unter 40 px."""
    min_px = E.GESICHT_MIN_PX if min_px is None else min_px
    return min_px if lange_seite >= 1600 else max(min(UNTERGRENZE_PX, min_px), min_px * lange_seite / 1600)


# ------------------------------------------------------------------ Rahmen (digiKam/MWG) <-> Bild
def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    s = max(0, x2 - x1) * max(0, y2 - y1)
    return s / (a[2] * a[3] + b[2] * b[3] - s + 1e-9)


def mwg_zu_box(area, W, H, orientierung):
    """MWG-Bereich (Mitte X/Y, W/H normalisiert, bezogen auf das UNgedrehte Bild) -> Pixelbox im angezeigten Bild."""
    x, y, w, h = float(area["X"]), float(area["Y"]), float(area["W"]), float(area["H"])
    if orientierung == 6:
        x, y, w, h = 1 - y, x, h, w
    elif orientierung == 8:
        x, y, w, h = y, 1 - x, h, w
    elif orientierung == 3:
        x, y = 1 - x, 1 - y
    # Schritt 200 (externe Prüfung): gespiegelte Ausrichtungen (manche Selfie-Kameras) - wie ImageOps.exif_transpose
    elif orientierung == 2:                            # waagrecht gespiegelt
        x = 1 - x
    elif orientierung == 4:                            # senkrecht gespiegelt
        y = 1 - y
    elif orientierung == 5:                            # an der Hauptdiagonale gespiegelt (TRANSPOSE)
        x, y, w, h = y, x, h, w
    elif orientierung == 7:                            # an der Nebendiagonale gespiegelt (TRANSVERSE)
        x, y, w, h = 1 - y, 1 - x, h, w
    return np.array([(x - w / 2) * W, (y - h / 2) * H, w * W, h * H])


def box_zu_mwg(box, W, H, orientierung):
    """Umkehrung von mwg_zu_box: Pixelbox im angezeigten Bild -> MWG-Bereich des UNgedrehten Bildes."""
    x, y = (box[0] + box[2] / 2) / W, (box[1] + box[3] / 2) / H
    w, h = box[2] / W, box[3] / H
    if orientierung == 6:
        x, y, w, h = y, 1 - x, h, w
    elif orientierung == 8:
        x, y, w, h = 1 - y, x, h, w
    elif orientierung == 3:
        x, y = 1 - x, 1 - y
    elif orientierung == 2:                            # Schritt 200: die Spiegelungen sind ihre eigene Umkehrung
        x = 1 - x
    elif orientierung == 4:
        y = 1 - y
    elif orientierung == 5:
        x, y, w, h = y, x, h, w
    elif orientierung == 7:
        x, y, w, h = 1 - y, 1 - x, h, w
    return {"X": round(x, 6), "Y": round(y, 6), "W": round(w, 6), "H": round(h, 6)}


def zuordnen(box, funde, benutzt):
    """Bestes gefundenes Gesicht für einen Rahmen: Mitte im (etwas größeren) Rahmen, höchste Überlappung."""
    bester, wert = None, 0.0
    for i, f in enumerate(funde):
        b = f[0]
        if i in benutzt:
            continue
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        rx, ry, rw, rh = box[0] - box[2] * 0.2, box[1] - box[3] * 0.2, box[2] * 1.4, box[3] * 1.4
        if not (rx <= cx <= rx + rw and ry <= cy <= ry + rh):
            continue
        w = iou(box, b) + 0.01
        if w > wert:
            bester, wert = i, w
    return bester


SUCHE_MELDEN_S = 0.25                 # Schritt 426: Abstand der Fortschrittsmeldungen beim Suchen (Oberfläche)
RAHMEN_PAKET = 400                    # Schritt 181: Fotos je ExifTool-Aufruf beim Einlesen der digiKam-Namen


def bilder_unter(ordner, abbruch=None):
    """Externe Prüfung 15.12.2026: Fotos unter ordner für Gesichter-/Tiersuche und Namen lernen - wie der Tag-Editor
    (Schritt 301/321) ohne versteckte Ordner (digiKam-Papierkorb „.dtrash“), Papierkorb/System, Verknüpfungen und
    Junctions, ohne den Sicherungsordner und ohne Dateien, die mit „_“ beginnen. abbruch(): True -> None."""
    s = E.SICHERUNG_ORDNER
    sich = (os.path.normcase(os.path.abspath(s)).rstrip("\\/") + os.sep) if s else None
    erg = []
    for w, unter, ns in os.walk(ordner):
        if abbruch and abbruch():
            return None
        unter[:] = sorted(u for u in unter if not u.startswith((".", "$RECYCLE", "System Volume Information"))
                          and not os.path.islink(os.path.join(w, u))
                          and not (hasattr(os.path, "isjunction") and os.path.isjunction(os.path.join(w, u)))
                          and not (sich and (os.path.normcase(os.path.abspath(os.path.join(w, u))) + os.sep)
                                   .startswith(sich)))
        erg += [os.path.join(w, n) for n in sorted(ns) if n.lower().endswith(E.ENDUNGEN) and not n.startswith("_")]
    return erg


def lies_rahmen(ziel, dateien=None, abbruch=None, fortschritt=None, wofuer=None,
                was="gesichter_suchen"):
    """Benannte Gesichtsrahmen (MWG) per ExifTool: {normcase(pfad): {"pfad", "orientierung", "rahmen":
    [(name, area)]}}. ziel = Ordner (rekursiv) oder None mit dateien = Liste von Fotos.
    abbruch (Schritt 111): Stopp-Abfrage - wirft ft_exiftool.ExifToolAbgebrochen.
    Schritt 181 (Nutzer 28.11.2026, 17.788 Fotos: „Kann man hier einen Fortschritt / Restzeit anzeigen?“): in Paketen
    zu RAHMEN_PAKET Fotos statt EINES Aufrufs über alle - dazwischen meldet `fortschritt` „<wofuer> – Namen aus digiKam
    einlesen: 2.400/17.788 Fotos, noch ca. 4 min“ (vorher minutenlang nur „Gesichter suchen …“)."""
    if dateien is None:
        dateien = bilder_unter(ziel)
    dateien = list(dateien)
    erg, z = {}, ft_zahlen.zahl
    start, uhr = time.time(), ft_zahlen.Restzeit()
    for a in range(0, len(dateien), RAHMEN_PAKET):
        teil = dateien[a:a + RAHMEN_PAKET]
        args = ["-j", "-n", "-struct", "-q", "-q", "-XMP-mwg-rs:RegionInfo", "-Orientation"] + teil
        res = ft_exiftool.run_exiftool(args, abbruch=abbruch) if abbruch else ft_exiftool.run_exiftool(args)
        try:
            daten = json.loads(res.stdout or "[]") if (res.stdout or "").strip() else []
        except ValueError as e:
            # Schritt 200 (externe Prüfung): abgeschnittene Ausgabe - verständliche Meldung statt JSONDecodeError
            raise RuntimeError(_er_text("unvollstaendig", fehler=e))
        for f in daten:
            liste = (f.get("RegionInfo") or {}).get("RegionList") or []
            liste = liste if isinstance(liste, list) else [liste]
            rahmen = [(str(r["Name"]), r["Area"]) for r in liste
                      if r.get("Name") and r.get("Area") and r.get("Type", "Face") == "Face"
                      and r["Area"].get("Unit", "normalized") == "normalized"]
            p = os.path.normpath(f["SourceFile"])
            erg[os.path.normcase(p)] = {"pfad": p, "orientierung": int(f.get("Orientation") or 1), "rahmen": rahmen}
        fertig = a + len(teil)
        if fortschritt and len(dateien) > RAHMEN_PAKET:
            # Schritt 227: Aufgabe aus dem Schlüssel `was` (wofuer nur noch für ältere Aufrufer)
            text = _er_text("namen_einlesen", "gesichter", aufgabe=wofuer or _er_text("aufgaben", was, ersatz=was),
                            nr=z(fertig), gesamt=z(len(dateien)))
            if fertig < len(dateien):
                text += _er_text("restzeit", zeit=ft_zahlen.restzeit_text(uhr.schaetze(time.time() - start, fertig, len(dateien))))
            ft_ausgabe.melde(fortschritt, text, art="aufgabe", was=was, teil="namen_einlesen", nr=fertig,
                             gesamt=len(dateien))                  # Schritt 211: Kennung statt Text auswerten
    return erg


def gesichter_eines_fotos(pfad, rahmen=None):
    """Alle Gesichter eines Fotos ab 40 px: [{"v", "box", "breite", "schaerfe", "sicherheit", "lang", "name",
    "ausschnitt" (PIL)}]. name = Name laut digiKam-Rahmen (oder '')."""
    from PIL import Image
    bild, faktor = lade_bild(pfad)
    W, H = bild.size
    funde = [f for f in finde_gesichter(bild) if f[1] >= GESICHT_SICHERHEIT and f[0][2] * faktor >= UNTERGRENZE_PX]
    namen = {}
    if rahmen:
        benutzt = set()
        for name, area in rahmen["rahmen"]:
            k = zuordnen(mwg_zu_box(area, W, H, rahmen["orientierung"]), funde, benutzt)
            if k is not None:
                benutzt.add(k); namen[k] = name
    erg = []
    for k, (b, sc, p) in enumerate(funde):
        try:
            gesicht = ausrichten(bild, p)
        except (np.linalg.LinAlgError, ValueError, ZeroDivisionError, FloatingPointError):
            continue     # externe Prüfung 15.12.2026: entartete Merkmalspunkte - nur dieses Gesicht auslassen
        m = max(b[2], b[3]) * 0.3
        aus = bild.crop((int(b[0] - m), int(b[1] - m), int(b[0] + b[2] + m), int(b[1] + b[3] + m)))
        aus.thumbnail((AUSSCHNITT_PX, AUSSCHNITT_PX), Image.LANCZOS)
        erg.append({"v": fingerabdruck(gesicht), "box": (b / 1.0).astype(np.float32), "breite": float(b[2] * faktor),
                    "schaerfe": float(gesicht_schaerfe(gesicht)), "sicherheit": sc, "lang": float(max(W, H) * faktor),
                    "name": namen.get(k, ""), "ausschnitt": aus, "bildgroesse": (W, H)})
    return erg


# ------------------------------------------------------------------ Lernsammlung
def sammlung_pfad():
    return os.path.join(daten_ordner(), "sammlung.npz")


def lade_sammlung():
    """{"v": (n,128), "name": [...], "pfad": [...]} - leer, wenn noch nicht gelernt."""
    p = sammlung_pfad()
    if not os.path.exists(p):
        return {"v": np.zeros((0, 128), np.float32), "name": np.array([], dtype=str), "pfad": np.array([], dtype=str),
                "stand": {}}
    with np.load(p, allow_pickle=False) as z:              # Schritt 169: Datei sofort wieder freigeben
        stand = json.loads(str(z["stand"])) if "stand" in z.files else {}
        return {"v": z["v"], "name": z["name"].astype(str), "pfad": z["pfad"].astype(str), "stand": stand}


def speichere_sammlung(s):
    os.makedirs(daten_ordner(), exist_ok=True)
    tmp = tmp_name(sammlung_pfad()) + ".npz"
    np.savez_compressed(tmp, v=np.asarray(s["v"], np.float32).reshape(-1, 128), name=np.asarray(s["name"], dtype=str),
                        pfad=np.asarray(s["pfad"], dtype=str), stand=np.array(json.dumps(s["stand"])))
    daten_ersetzen(tmp, sammlung_pfad())


DATEN_ERSETZEN_VERSUCHE, DATEN_ERSETZEN_PAUSE = 8, 0.25


def tmp_name(ziel):
    """Schritt 199 (Code-Prüfung): Zwischendatei je Prozess und Thread - speicherten Lauf und Fenster gleichzeitig,
    benutzten beide „<datei>.tmp“, und das zweite Ersetzen schlug fehl."""
    return f"{ziel}.{os.getpid()}-{threading.get_ident()}.tmp"


def daten_ersetzen(tmp, ziel):
    """os.replace mit kurzer Wiederholung (Schritt 169): Unter Windows schlägt das Ersetzen fehl, solange ein anderer
    Thread die Zieldatei gerade liest (Hintergrund-Auffrischung der Seite „Gesichter“) oder OneDrive sie kurz sperrt."""
    for versuch in range(DATEN_ERSETZEN_VERSUCHE):
        try:
            os.replace(tmp, ziel)
            return
        except PermissionError:
            if versuch == DATEN_ERSETZEN_VERSUCHE - 1:
                try:                                   # externe Prüfung 15.12.2026: keine verwaiste .tmp.npz
                    os.remove(tmp)
                except OSError:
                    pass
                raise
            time.sleep(DATEN_ERSETZEN_PAUSE)


def zwischenspeichern(speichern):
    """Schritt 413 (externe Prüfung): Speichern mitten in einer langen Suche - ist die Datei gerade gesperrt, geht die Suche
    weiter; beim nächsten Mal wird wieder alles gespeichert, und das Speichern am Ende meldet einen Fehler wie bisher."""
    try:
        speichern()
        return True
    except OSError:
        return False


def loesche_lernsammlung():
    """Lernsammlung und alle Gesichter-Daten löschen (Datenschutz). Schritt 169: Datei für Datei mit Wiederholung
    (eine gerade gelesene Datei lässt sich unter Windows kurz nicht löschen) - Rückgabe (gelöscht, nicht gelöscht),
    damit die Meldung nie „alles gelöscht“ sagt, wenn etwas übrig blieb."""
    return loesche_ordner(daten_ordner())


def loesche_ordner(ordner):
    """Datenordner Datei für Datei löschen (mit Wiederholung) -> (gelöscht, nicht gelöscht). Schritt 199 (Code-
    Prüfung): auch ein liegen gebliebener „<ordner>.vor_import“ (abgebrochener Import) - darin stecken ebenfalls
    Fingerabdrücke, „Daten löschen“ ließ ihn stehen."""
    geloescht, uebrig = 0, []
    for d_ordner in (ordner, ordner + ".vor_import"):
        for _runde in range(3):                        # Schritt 554: kam währenddessen noch ein Ausschnitt dazu, gleich noch einmal
            if not os.path.isdir(d_ordner):
                break
            g, u = _loesche_baum(d_ordner)
            geloescht += g
            if u:
                uebrig += u
                break
    return geloescht, uebrig


def _loesche_baum(ordner):
    geloescht, uebrig = 0, []
    for wurzel, _, dateien in os.walk(ordner, topdown=False):
        for d in dateien:
            p = os.path.join(wurzel, d)
            for versuch in range(DATEN_ERSETZEN_VERSUCHE):
                try:
                    os.remove(p)
                    geloescht += 1
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    if versuch == DATEN_ERSETZEN_VERSUCHE - 1:
                        uebrig.append(p)
                    else:
                        time.sleep(DATEN_ERSETZEN_PAUSE)
        try:
            os.rmdir(wurzel)
        except OSError:
            pass
    return geloescht, uebrig


def lerne_bibliothek(bibliothek, fortschritt=print, abbruch=lambda: False):
    """Lernsammlung aus allen benannten Gesichtern der Foto-Bibliothek aufbauen bzw. ergänzen: nur Fotos, die neu
    sind oder sich seit dem letzten Lernen geändert haben. Gibt (fotos_gelesen, fotos_zu_lernen, gesichter_gesamt,
    personen) zurück - Schritt 111: gelesen = wirklich bearbeitet (beim Stoppen weniger als zu_lernen)."""
    s = lade_sammlung()
    ft_ausgabe.melde(fortschritt, _er_text("lernen_start", "gesichter", ordner=bibliothek), art="aufgabe", was="gesichter_lernen",
                     teil="start")
    try:
        rahmen = lies_rahmen(bibliothek, abbruch=abbruch, fortschritt=fortschritt, was="gesichter_lernen")
    except ft_exiftool.ExifToolAbgebrochen:
        fortschritt(_er_text("lernen_abbruch_einlesen", "gesichter"))
        return 0, None, len(s["v"]), len(set(s["name"]))       # None = gestoppt, bevor gezählt war
    alle = {k: r for k, r in rahmen.items() if r["rahmen"]}
    stand = dict(s["stand"])
    zu_tun = []
    for k, r in alle.items():
        try:
            mt = os.path.getmtime(r["pfad"])
        except OSError:
            continue
        if stand.get(k) != round(mt, 2):
            zu_tun.append((k, r, round(mt, 2)))
    # Schritt 493 (Code-Prüfung, wie Schritt 193 bei den Haustieren): nur vergessen, was in der Bibliothek KEINEN
    # benannten Rahmen mehr trägt oder nicht mehr existiert. Vorher fiel alles weg, was nicht in der Bibliothek lag -
    # auch die im Fenster bestätigten Gesichter aus einem Bilderordner außerhalb der Foto-Bibliothek.
    weg = {k for k in stand if (k in rahmen and not rahmen[k]["rahmen"]) or not os.path.exists(k)}
    behalten = np.array([os.path.normcase(p) not in weg and os.path.normcase(p) not in {k for k, _, _ in zu_tun}
                         for p in s["pfad"]], dtype=bool) if len(s["pfad"]) else np.zeros(0, bool)
    v, name, pfad = list(s["v"][behalten]), list(s["name"][behalten]), list(s["pfad"][behalten])
    for k in weg:
        stand.pop(k, None)
    start = time.time()
    bild_ordner = os.path.join(daten_ordner(), "personen_bilder")
    os.makedirs(bild_ordner, exist_ok=True)
    groesstes = {}                                            # Personenbild: größtes Gesicht je Person
    z = ft_zahlen.zahl
    uhr = ft_zahlen.Restzeit()
    gelesen = 0
    for nr, (k, r, mt) in enumerate(zu_tun, 1):
        start += E.pause_abwarten()                           # Schritt 486: ❚❚ Pause
        if abbruch():
            fortschritt(_er_text("lernen_abbruch"))
            break
        gelesen = nr
        try:
            for g in gesichter_eines_fotos(r["pfad"], r):
                if g["name"]:
                    v.append(g["v"]); name.append(g["name"]); pfad.append(r["pfad"])
                    ziel = os.path.join(bild_ordner, hashlib.sha1(g["name"].encode("utf-8")).hexdigest()[:16] + ".jpg")
                    if not os.path.exists(ziel) or g["name"] in groesstes:
                        if g["breite"] > groesstes.get(g["name"], 0):
                            groesstes[g["name"]] = g["breite"]
                            bild = g["ausschnitt"].copy(); bild.thumbnail((96, 96))
                            bild.save(ziel, quality=88)
            stand[k] = mt
        except Exception as e:
            ft_ausgabe.melde(fortschritt, _er_text("nicht_lesbar", "gesichter", pfad=r["pfad"], fehler=e), stufe="warnung")
        if nr % 50 == 0 or nr == len(zu_tun):
            text = _er_text("lernen_fortschritt", "gesichter", nr=z(nr), gesamt=z(len(zu_tun)))
            if nr < len(zu_tun):
                text += _er_text("restzeit", zeit=ft_zahlen.restzeit_text(uhr.schaetze(time.time() - start, nr, len(zu_tun))))
            ft_ausgabe.melde(fortschritt, text, art="aufgabe", was="gesichter_lernen", teil=None, nr=nr,
                             gesamt=len(zu_tun))
            if nr % 500 == 0:
                zwischenspeichern(lambda: speichere_sammlung({"v": v, "name": name, "pfad": pfad, "stand": stand}))
    speichere_sammlung({"v": v, "name": name, "pfad": pfad, "stand": stand})
    return gelesen, len(zu_tun), len(v), len(set(name))


def sammlung_ergaenzen(eintraege):
    """Nach dem Schreiben: [(pfad, name, v)] in die Lernsammlung aufnehmen (Stand des Fotos aktualisieren).
    Schritt 193 (Code-Prüfung): derselbe Fingerabdruck desselben Fotos wird ersetzt statt verdoppelt - nach einer
    Korrektur stand er sonst unter altem und neuem Namen, Vorschläge wurden nie mehr „sicher“."""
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


# ------------------------------------------------------------------ Gesichter je Ordner
def _lies_json(pfad):
    """JSON-Datei lesen (Datei sofort wieder schließen); fehlt sie: {}."""
    if not os.path.exists(pfad):
        return {}
    # Schritt 259 (Code-Prüfung): zu tief verschachtelt (RecursionError, bzw. erst beim Speichern) oder keine Tabelle
    # = beschädigt, wie unlesbares JSON (ValueError) - die Aufrufer fangen genau das
    try:
        with open(pfad, encoding="utf-8-sig") as f:
            daten = json.load(f)
    except RecursionError:
        raise ValueError(pfad) from None
    if not isinstance(daten, dict) or ft_zahlen.zu_tief(daten):
        raise ValueError(pfad)
    return daten


def ordner_kennung(ordner):
    return hashlib.sha1(os.path.normcase(os.path.normpath(ordner)).encode("utf-8")).hexdigest()[:12]


def hat_daten(ordner=None):
    """Schritt 163/169: Gibt es Gesichter-Daten zu DIESEM Bilderordner (er wurde schon nach Gesichtern durchsucht)?
    Nur Dateiprüfung (kein onnxruntime, kein Einlesen). Die Lernsammlung allein zählt nicht mehr: ohne Daten zum
    Ordner gibt es dort keine offenen Gesichter - vorher durchsuchte z. B. jeder Programmstart und jeder halb getippte
    Pfad („C:\\“) den ganzen Ordner bzw. das ganze Laufwerk, sobald einmal gelernt war."""
    return bool(ordner) and os.path.exists(os.path.join(daten_ordner(), "ordner_" + ordner_kennung(ordner),
                                                        "index.json"))


def betroffene_fotos(pfade, basis=None):
    """Schritt 93 (nur lesend): Wie viele dieser Fotos haben schon Gesichter-Daten (im Fenster „Gesichter“
    durchsucht) und bei wie vielen davon gibt es Entscheidungen, die noch nicht in die Fotos geschrieben sind?
    Für den Hinweis vor dem Umbenennen in „Ordner bereinigen“ - die Daten hängen am Dateinamen. -> (mit_daten,
    mit_entscheidungen). Schritt 193: basis = anderer Datenordner (ft_tiere.daten_ordner(), gleicher Aufbau)."""
    basis = basis or daten_ordner()
    cache = {}                                          # Ordner -> (fotos {normcase(rel): ids}, ids mit Entscheidung)

    def daten(o):
        if o not in cache:
            d = os.path.join(basis, "ordner_" + ordner_kennung(o))
            if os.path.isdir(d):
                fotos = {os.path.normcase(r): f.get("ids", [])
                         for r, f in (_lies_json(os.path.join(d, "index.json")).get("fotos") or {}).items()}
                entsch = {int(k) for k in (_lies_json(os.path.join(d, "entscheidungen.json")).get("entsch") or {})}
                cache[o] = (fotos, entsch)
            else:
                cache[o] = None
        return cache[o]

    mit_daten = mit_entsch = 0
    for p in pfade:
        p = os.path.abspath(p)
        o = os.path.dirname(p)
        while True:                                     # Gesichter-Ordner kann auch ein Oberordner sein
            dat = daten(o)
            if dat:
                ids = dat[0].get(os.path.normcase(os.path.relpath(p, o)))
                if ids is not None:
                    mit_daten += 1
                    mit_entsch += any(i in dat[1] for i in ids)
                    break
            oben = os.path.dirname(o)
            if oben == o:
                break
            o = oben
    return mit_daten, mit_entsch


def fotos_neu_untersuchen(pfade, basis=None):
    """Schritt 199 (Code-Prüfung): nach „Lauf rückgängig“ diese Fotos in den Daten unter basis (Gesichter bzw.
    ft_tiere.daten_ordner()) als „neu untersuchen“ markieren - das Wiederherstellen behält das Änderungsdatum, die
    gespeicherten Funde/Namen passten sonst nicht mehr zur Datei. -> Anzahl markierter Fotos."""
    basis = basis or daten_ordner()
    geaendert = {}                                      # index-Datei -> Inhalt
    zahl = 0
    for p in pfade:
        p = os.path.abspath(p)
        o = os.path.dirname(p)
        while True:
            idx = os.path.join(basis, "ordner_" + ordner_kennung(o), "index.json")
            if idx in geaendert or os.path.isfile(idx):
                try:
                    daten = geaendert.get(idx) or _lies_json(idx)
                except (OSError, ValueError):
                    daten = None
                if daten is not None:
                    fotos = daten.get("fotos") or {}
                    rel = next((r for r in fotos if os.path.normcase(r) == os.path.normcase(os.path.relpath(p, o))),
                               None)
                    if rel is not None:
                        fotos[rel]["mtime"] = None
                        geaendert[idx] = daten
                        zahl += 1
                        break
            oben = os.path.dirname(o)
            if oben == o:
                break
            o = oben
    for idx, daten in geaendert.items():
        OrdnerDaten._json(idx, daten)
    return zahl


class OrdnerDaten:
    """Gesichter eines Bilderordners samt Entscheidungen. Fotos werden nur (neu) untersucht, wenn sie neu sind oder
    sich geändert haben; Entscheidungen gehen dabei über die Rahmenposition auf die neu gefundenen Gesichter über.
    Schritt 186: ft_tiere.TierDaten erbt davon (WAS, lies_namen, lade/speichere/foto_aufnehmen überschrieben)."""
    WAS = "Gesichter"
    KENNUNG = "gesichter"                 # Schritt 211: Schlüssel für die Kennung der Fortschrittszeilen

    def lies_namen(self, dateien, abbruch, fortschritt):
        """Namen aus digiKam für die zu untersuchenden Fotos (hier: benannte Gesichtsrahmen)."""
        return lies_rahmen(None, dateien, abbruch=abbruch, fortschritt=fortschritt, was=f"{self.KENNUNG}_suchen")

    def __init__(self, ordner):
        self.ordner = os.path.normpath(ordner)
        self.pfad = os.path.join(daten_ordner(), "ordner_" + ordner_kennung(ordner))
        self.bilder = os.path.join(self.pfad, "bilder")
        os.makedirs(self.bilder, exist_ok=True)
        self.index_datei = os.path.join(self.pfad, "index.json")
        self.daten_datei = os.path.join(self.pfad, "gesichter.npz")
        self.entsch_datei = os.path.join(self.pfad, "entscheidungen.json")
        self.lade()

    # ---- laden/speichern
    def lade(self):
        idx = _lies_json(self.index_datei)
        self.fotos = idx.get("fotos", {})              # rel -> {"mtime", "ids": [...]}
        self.naechste_id = idx.get("naechste_id", 0)
        self.g = {}                                    # id -> {"rel","v","box","breite","schaerfe","lang","name","groesse"}
        if os.path.exists(self.daten_datei):
            # Schritt 169: jedes Feld EINMAL lesen und die Datei sofort schließen - NpzFile liest bei jedem z[...]
            # das ganze Feld neu (vorher je Gesicht 9-mal: 2.000 Gesichter ≈ 6 s und ~2 GB); offen gehalten
            # verhinderte die Datei außerdem unter Windows das Speichern anderer Threads
            with np.load(self.daten_datei, allow_pickle=False) as z:
                ids, rel, v, box = z["id"], z["rel"], z["v"], z["box"]
                info, name, groesse = z["info"], z["name"], z["groesse"]
            for k, i in enumerate(ids):
                self.g[int(i)] = {"rel": str(rel[k]), "v": v[k], "box": box[k],
                                  "breite": float(info[k][0]), "schaerfe": float(info[k][1]),
                                  "lang": float(info[k][2]), "name": str(name[k]),
                                  "groesse": (int(groesse[k][0]), int(groesse[k][1]))}
        self.bereinige_geladenes()
        self.lade_entscheidungen()

    def bereinige_geladenes(self):
        """Schritt 255 (Code-Prüfung): Daten können aus einer fremden Export-Datei stammen („Alles importieren“). Nur
        Fotos INNERHALB des Ordners und ganze Zahlen als Kennungen - vorher ließ ein Eintrag „..\\..\\Bilder\\x“ das
        Suchen fremde JPG-Dateien löschen und „Foto öffnen“ ein beliebiges Programm starten."""
        import ft_problemfotos
        rel_ok = lambda r: isinstance(r, str) and ft_problemfotos.foto_im_ordner(self.ordner, r) is not None
        zahl_ok = lambda i: isinstance(i, int) and not isinstance(i, bool)
        fotos = self.fotos if isinstance(self.fotos, dict) else {}
        self.fotos = {r: dict(f, ids=[i for i in (f.get("ids") or []) if zahl_ok(i)])
                      for r, f in fotos.items() if rel_ok(r) and isinstance(f, dict)
                      and isinstance(f.get("ids") or [], list)}
        self.g = {i: g for i, g in self.g.items() if rel_ok(g.get("rel"))}
        if not zahl_ok(self.naechste_id):
            self.naechste_id = max(self.g, default=-1) + 1

    @staticmethod
    def _entsch_aus(d):
        return ({int(k): e for k, e in (d.get("entsch") or {}).items()},
                # Schritt 215: Rückgängig-Einträge mit Aktion/Anzahl/Namen (ältere Dateien: fertiger „text“)
                [dict(r, alt={int(k): a for k, a in r["alt"].items()}) for r in d.get("rueck", [])])

    def lade_entscheidungen(self):
        self.entsch, self.rueck = self._entsch_aus(_lies_json(self.entsch_datei))
        self._basis = (dict(self.entsch), list(self.rueck))       # Schritt 199: Stand beim Laden/letzten Speichern

    def speichere(self):
        ids = sorted(self.g)
        tmp = tmp_name(self.daten_datei) + ".npz"
        np.savez_compressed(
            tmp, id=np.array(ids, dtype=np.int64),
            v=np.array([self.g[i]["v"] for i in ids], np.float32).reshape(-1, 128),
            rel=np.array([self.g[i]["rel"] for i in ids], dtype=str),
            box=np.array([self.g[i]["box"] for i in ids], np.float32).reshape(-1, 4),
            info=np.array([(self.g[i]["breite"], self.g[i]["schaerfe"], self.g[i]["lang"]) for i in ids],
                          np.float32).reshape(-1, 3),
            name=np.array([self.g[i]["name"] for i in ids], dtype=str),
            groesse=np.array([self.g[i]["groesse"] for i in ids], np.int32).reshape(-1, 2))
        daten_ersetzen(tmp, self.daten_datei)
        self._json(self.index_datei, {"version": DATEN_VERSION, "fotos": self.fotos, "naechste_id": self.naechste_id})
        self.speichere_entscheidungen()

    def speichere_entscheidungen(self):
        """Schritt 199 (Code-Prüfung): Lauf (Gesichter/Tiere am Laufende) und offenes Fenster haben je EIGENE Daten
        desselben Ordners - vorher gewann, wer zuletzt speicherte (Entscheidungen im Fenster während der Suche gingen
        verloren, oder das Fenster schrieb alte IDs über die übertragenen). Jetzt Abgleich mit der Datei: was nur der
        andere seit unserem letzten Stand geändert hat, wird übernommen; was wir geändert haben, gilt.
        Schritt 247 (externe Prüfung): Lesen-Abgleichen-Schreiben unter einer Sperre - speicherten Lauf und Fenster im
        selben Augenblick, konnte sonst das zweite Schreiben den Abgleich des ersten überschreiben."""
        with _ENTSCH_SPERRE:
            self._speichere_entscheidungen()

    def _speichere_entscheidungen(self):
        basis_e, basis_r = getattr(self, "_basis", ({}, []))
        try:
            if not os.path.exists(self.entsch_datei):
                raise FileNotFoundError(self.entsch_datei)        # (noch) keine Datei: nur unser Stand
            platte_e, platte_r = self._entsch_aus(_lies_json(self.entsch_datei))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            platte_e, platte_r = basis_e, basis_r                  # nicht lesbar: nur unser Stand
        erg = {}
        for i in set(basis_e) | set(self.entsch) | set(platte_e):
            unser, ihr, alt = self.entsch.get(i), platte_e.get(i), basis_e.get(i)
            wert = ihr if (unser == alt and ihr != alt) else unser
            if wert is not None:
                erg[i] = wert
        self.entsch.clear()
        self.entsch.update(erg)
        if self.rueck == basis_r and platte_r != basis_r:
            self.rueck[:] = platte_r
        self._json(self.entsch_datei, {"entsch": self.entsch, "rueck": self.rueck[-200:]})
        self._basis = (dict(self.entsch), list(self.rueck))

    @staticmethod
    def _json(pfad, daten):
        tmp = tmp_name(pfad)                           # Schritt 199: eigener Name je Thread (Lauf + Fenster)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False)
        daten_ersetzen(tmp, pfad)

    def voll(self, rel):
        return os.path.join(self.ordner, rel)

    def ausschnitt_pfad(self, i):
        return os.path.join(self.bilder, f"{int(i)}.jpg")       # Schritt 255: nur Zahlen (nie ein Pfad)

    AUSSCHNITT_RAND = 0.3                                       # Rand um den Rahmen, wie beim Suchen (Tiere: 0.1)

    def gross_pfad(self, i):
        """Schritt 551: der größere Ausschnitt für „Groß“ (gibt es erst nach dem ersten Anzeigen)."""
        return os.path.join(self.bilder, f"{int(i)}_gross.jpg")

    def ausschnitt_datei(self, i, px):
        """Datei für die Anzeige in px Punkten: der große Ausschnitt nur, wenn es ihn gibt und er zum kleinen gehört."""
        klein = self.ausschnitt_pfad(i)
        if px > AUSSCHNITT_PX:
            gross = self.gross_pfad(i)
            try:
                if os.path.getmtime(gross) >= os.path.getmtime(klein):
                    return gross
            except OSError:
                pass
        return klein

    def ausschnitt_entfernen(self, i):
        """Beide Ausschnitte löschen (fehlt der große, ist das in Ordnung)."""
        try:
            os.remove(self.gross_pfad(i))
        except OSError:
            pass
        os.remove(self.ausschnitt_pfad(i))

    # ---- suchen
    def braucht_suche(self, pfad):
        rel = os.path.relpath(pfad, self.ordner)
        try:
            mt = round(os.path.getmtime(pfad), 2)
        except OSError:
            return False
        # Schritt 199 (Code-Prüfung): wieder nur das Änderungsdatum. Der Größenvergleich aus Schritt 193 schlug nach JEDEM
        # Schreiben mit -P an (KI-Lauf, Tag-Editor, das jeweils andere Modul) - Gesichter und Tiere wurden ständig neu
        # durchsucht. „Lauf rückgängig“ markiert die wiederhergestellten Fotos jetzt selbst (fotos_neu_untersuchen).
        return self.fotos.get(rel, {}).get("mtime") != mt

    def foto_aufnehmen(self, pfad, rahmen=None):
        """Ein Foto (neu) untersuchen. Entscheidungen alter Gesichter gehen auf die neuen über (Rahmen überlappt)."""
        rel = os.path.relpath(pfad, self.ordner)
        alte = {i: self.g[i] for i in self.fotos.get(rel, {}).get("ids", []) if i in self.g}
        neue_ids = []
        for g in gesichter_eines_fotos(pfad, rahmen):
            i = self.naechste_id
            self.naechste_id += 1
            g["ausschnitt"].save(self.ausschnitt_pfad(i), quality=88)
            self.g[i] = {"rel": rel, "v": g["v"], "box": g["box"], "breite": g["breite"], "schaerfe": g["schaerfe"],
                         "lang": g["lang"], "name": g["name"], "groesse": g["bildgroesse"]}
            neue_ids.append(i)
        for a, ga in alte.items():                      # Entscheidungen übertragen
            e = self.entsch.pop(a, None)
            if e is not None:
                ziel = max(neue_ids, key=lambda j: iou(ga["box"], self.g[j]["box"]), default=None)
                if ziel is not None and iou(ga["box"], self.g[ziel]["box"]) > 0.4:
                    if not (e["a"] == "name" and self.g[ziel]["name"] == e.get("n")):   # inzwischen geschrieben
                        self.entsch[ziel] = e
            self.g.pop(a, None)
            try:
                self.ausschnitt_entfernen(a)
            except OSError:
                pass
        self.fotos[rel] = {"mtime": round(os.path.getmtime(pfad), 2), "ids": neue_ids}

    NAMEN_QUELLE = "Namen aus den Fotos"   # Schritt 193: Tiere lesen Tiernamen aus Tags; Doku-Runde 201: ohne digiKam
    NAMEN_ABBRUCH = "vorhandenen Namen"

    def suche(self, dateien=None, fortschritt=print, abbruch=lambda: False, mit_namen=True):
        """Alle (oder die genannten) Fotos des Ordners untersuchen, die neu sind oder sich geändert haben."""
        ganz = dateien is None
        if ganz:
            dateien = bilder_unter(self.ordner)
        zu_tun = [p for p in dateien if self.braucht_suche(p)]
        entfernt = False
        if ganz:                                       # gelöschte/verschobene Fotos vergessen
            # Schritt 493 (Code-Prüfung): nur, wenn das Foto WIRKLICH weg ist - ein Unterordner, der gerade nicht
            # erreichbar ist (Netzlaufwerk getrennt, Ordner gesperrt), behält seine Daten und offenen Entscheidungen
            listen = {}
            for rel in [r for r in self.fotos if not os.path.exists(self.voll(r))
                        and ft_zahlen.wirklich_weg(self.voll(r), listen)]:
                entfernt = True
                for i in self.fotos[rel]["ids"]:
                    self.g.pop(i, None); self.entsch.pop(i, None)
                    try:                               # Schritt 200 (externe Prüfung): Ausschnitt nicht verwaisen
                        self.ausschnitt_entfernen(i)
                    except OSError:
                        pass
                del self.fotos[rel]
        if not zu_tun:
            # Schritt 247 (externe Prüfung): auch dann speichern - sonst waren die Ausschnitte gelöscht, die Daten auf
            # der Platte kannten die Fotos aber weiter (Geister-Einträge ohne Bild)
            if entfernt:
                self.speichere()
            return 0
        if mit_namen and len(zu_tun) > RAHMEN_PAKET:   # Schritt 181: sagen, was jetzt passiert
            ft_ausgabe.melde(fortschritt, _er_text("suche_start", self.KENNUNG, anzahl=ft_zahlen.zahl(len(zu_tun))),
                             art="aufgabe",
                             was=f"{self.KENNUNG}_suchen", teil="start")
        try:                                           # Schritt 111: auch das Einlesen der Namen lässt sich stoppen
            rahmen = self.lies_namen(zu_tun, abbruch, fortschritt) if mit_namen else {}
        except ft_exiftool.ExifToolAbgebrochen:
            fortschritt(_er_text("suche_abbruch_einlesen", self.KENNUNG))
            return 0
        start = time.time()
        z, uhr, gelesen = ft_zahlen.zahl, ft_zahlen.Restzeit(), 0
        gemeldet = start
        for nr, p in enumerate(zu_tun, 1):
            gewartet = E.pause_abwarten()                     # Schritt 486: ❚❚ Pause
            start += gewartet
            gemeldet += gewartet
            if abbruch():
                fortschritt(_er_text("suche_abbruch"))
                break
            gelesen = nr
            try:
                self.foto_aufnehmen(p, rahmen.get(os.path.normcase(os.path.normpath(p))))
            except Exception as e:
                ft_ausgabe.melde(fortschritt, _er_text("nicht_lesbar", self.KENNUNG, pfad=os.path.relpath(p, self.ordner), fehler=e), stufe="warnung")
            # Schritt 426: in der Oberfläche mehrmals je Sekunde melden (die Zeile ersetzt sich dort) - alle 25 Fotos sprang
            # der Balken. Auf der Befehlszeile weiter alle 25.
            jetzt = time.time()
            if nr % 25 == 0 or nr == len(zu_tun) or (ft_ausgabe.HOERER is not None and jetzt - gemeldet >= SUCHE_MELDEN_S):
                gemeldet = jetzt
                text = _er_text("suche_fortschritt", self.KENNUNG, nr=z(nr), gesamt=z(len(zu_tun)))
                if nr < len(zu_tun) and (nr >= 25 or jetzt - start >= 3):     # das erste Foto lädt das Modell mit
                    text += _er_text("restzeit", zeit=ft_zahlen.restzeit_text(uhr.schaetze(time.time() - start, nr, len(zu_tun))))
                ft_ausgabe.melde(fortschritt, text, art="aufgabe", was=f"{self.KENNUNG}_suchen", teil=None, nr=nr,
                                 gesamt=len(zu_tun))
                if nr % 25 == 0 and nr < len(zu_tun):           # Schritt 375 (externe Prüfung): am Ende speichert die Zeile darunter
                    zwischenspeichern(self.speichere)
        self.speichere()
        return gelesen                                 # Schritt 111: wirklich untersuchte Fotos (beim Stoppen weniger)


# ------------------------------------------------------------------ Vorschläge und Gruppen
class Vorschlaege:
    """Vorschläge, Gruppen und Entscheidungen über den Gesichtern eines Ordners (ohne Oberfläche)."""

    def __init__(self, od, sammlung=None):
        self.od = od
        s = sammlung or lade_sammlung()
        self.G, self.gnamen = np.asarray(s["v"], np.float32).reshape(-1, 128), np.asarray(s["name"], dtype=str)
        gpfade = collections.defaultdict(list)
        for j, p in enumerate(s["pfad"]):
            gpfade[os.path.normcase(os.path.normpath(str(p)))].append(j)
        self.ids = sorted(od.g)
        self.pos = {i: k for k, i in enumerate(self.ids)}
        self.v = np.array([od.g[i]["v"] for i in self.ids], np.float32).reshape(-1, 128)
        self.foto = np.array([od.g[i]["rel"] for i in self.ids], dtype=str)
        self.vorh = np.array([od.g[i]["name"] for i in self.ids], dtype=str)
        self.selbes = [gpfade.get(os.path.normcase(od.voll(od.g[i]["rel"])), []) for i in self.ids]
        self.einstellen()

    # ---- Einstellungen
    def einstellen(self):
        self.sicher, self.unsicher = VORSCHLAG_STUFEN[int(E.GESICHT_VORSCHLAEGE)]
        self.gruppe_grenze = GRUPPEN_STUFEN[int(E.GESICHT_GRUPPIERUNG)]
        sichtbar = []
        for i in self.ids:
            g = self.od.g[i]
            sichtbar.append(g["breite"] >= mindestbreite(g["lang"]) and g["schaerfe"] >= E.GESICHT_MIN_SCHAERFE)
        self.sichtbar = np.array(sichtbar, dtype=bool)
        self._stand = None                             # Schritt 579: andere Grenzen - alles neu
        self.berechne()

    # ---- Zustand
    def status(self, k):
        e = self.od.entsch.get(self.ids[k])
        if e:
            return e["a"]
        if self.vorh[k]:
            return "vorhanden"
        return None if self.sichtbar[k] else "ausgeblendet"

    def name_von(self, k):
        e = self.od.entsch.get(self.ids[k], {})
        if e.get("a") == "name":
            return e["n"]
        if self.vorh[k] and e.get("a") in (None, "behalten"):
            return str(self.vorh[k])
        return None

    def personen(self):
        neu = {e["n"] for e in self.od.entsch.values() if e["a"] == "name"}
        return sorted(set(self.gnamen) | neu | {n for n in self.vorh if n}, key=str.lower)

    # ---- Berechnung
    def _grund(self):
        """Schritt 579: Ähnlichkeit jedes Gesichts zu jedem GELERNTEN Namen - ändert sich im offenen Fenster nie, also nur einmal rechnen
        (in Teilen, die ganze Tabelle brauchte bei großen Sammlungen mehrere hundert MB)."""
        if getattr(self, "_grund_merker", None) is None:
            n = len(self.ids)
            reihe = np.argsort(self.gnamen, kind="stable")
            ns, G = self.gnamen[reihe], self.G[reihe]
            stelle = np.empty(len(reihe), dtype=np.int64); stelle[reihe] = np.arange(len(reihe))
            starts = np.r_[0, np.where(ns[1:] != ns[:-1])[0] + 1] if len(ns) else np.zeros(0, dtype=np.int64)
            P = np.empty((n, len(starts)), np.float32)
            for a in range(0, n if len(starts) else 0, 1000):
                S = self.v[a:a + 1000] @ G.T
                for k in range(a, min(a + 1000, n)):
                    if self.selbes[k]:
                        S[k - a, stelle[self.selbes[k]]] = -1.0
                P[a:a + 1000] = np.maximum.reduceat(S, starts, axis=1)
            je_foto = collections.defaultdict(list)
            for k, rel in enumerate(self.foto.tolist()):
                je_foto[rel].append(k)
            self._grund_merker = ns[starts], P, dict(je_foto)
        return self._grund_merker

    def berechne(self):
        """Schritt 579 (Nutzer: „Programm reagiert beim Drücken von ‚Ignorieren‘ oft sehr langsam“): nach einer Entscheidung nur die Fotos
        neu, die sie betrifft - vorher wurden nach jedem Klick alle Gesichter mit allen gelernten neu verglichen (mehrere Sekunden)."""
        n = len(self.ids)
        entsch = {i: e for i, e in self.od.entsch.items() if i in self.pos}
        best = [self.pos[i] for i, e in entsch.items() if e["a"] == "name"]
        if not (len(self.G) or best) or not n:
            self.p1 = np.array([""] * n, dtype=object); self.p2 = np.array([""] * n, dtype=object)
            self.s1 = np.full(n, -1.0); self.s2 = np.full(n, -1.0)
            self.doppelt = {}                          # Schritt 194: k -> vergebener, viel ähnlicherer Name
            self.pnamen = np.array([], dtype=str); self.P = np.zeros((n, 0))
            self._stand = None
            return
        gnamen, PG, je_foto = self._grund()
        alt = getattr(self, "_stand", None)            # (Entscheidungen, bestätigte Namen) der letzten Berechnung
        bestaetigt = {k: entsch[self.ids[k]]["n"] for k in best}
        zeilen = None                                  # None = alle neu
        if alt is not None:
            zeilen = {self.pos[i] for i in alt[0].keys() | entsch.keys() if alt[0].get(i) != entsch.get(i)}
        if alt is None or alt[1] != bestaetigt:
            pnamen = np.unique(np.concatenate([gnamen, np.array(list(bestaetigt.values()), dtype=str)]))
            P = np.full((n, len(pnamen)), -np.inf, np.float32)
            P[:, np.searchsorted(pnamen, gnamen)] = PG
            if best:
                S = self.v @ self.v[best].T
                for j, (b, nm) in enumerate(bestaetigt.items()):
                    S[je_foto[str(self.foto[b])], j] = -1.0
                    c = np.searchsorted(pnamen, nm)
                    np.maximum(P[:, c], S[:, j], out=P[:, c])
            if zeilen is not None:
                if np.array_equal(pnamen, self.pnamen):
                    zeilen |= set(np.nonzero((P != self.P).any(axis=1))[0].tolist())
                else:                                  # ein Name kam dazu oder fiel weg
                    zeilen = None
            self.pnamen, self.P = pnamen, P
        self._stand = entsch, bestaetigt
        if zeilen is None:
            self.p1 = np.array([""] * n, dtype=object); self.p2 = np.array([""] * n, dtype=object)
            self.s1 = np.full(n, -1.0); self.s2 = np.full(n, -1.0)
            self.doppelt = {}
            fotos, ziel = list(je_foto), np.arange(n)
        else:
            fotos = list(dict.fromkeys(str(self.foto[k]) for k in sorted(zeilen)))
            ziel = np.array([k for f in fotos for k in je_foto[f]], dtype=np.int64)
            for k in ziel.tolist():
                self.doppelt.pop(k, None)
        if not len(ziel):
            return
        beste = np.argsort(-self.P[ziel], axis=1)[:, :6]
        self.p1[ziel] = self.pnamen[beste[:, 0]].astype(object)
        self.s1[ziel] = self.P[ziel, beste[:, 0]]
        if self.P.shape[1] > 1:
            self.p2[ziel] = self.pnamen[beste[:, 1]].astype(object)
            self.s2[ziel] = self.P[ziel, beste[:, 1]]
        else:
            self.p2[ziel], self.s2[ziel] = "", -1.0
        top = dict(zip(ziel.tolist(), beste))
        # je Foto jeder Name höchstens einmal vorschlagen (bestätigte/vorhandene Namen sind vergeben)
        pidx = {p: j for j, p in enumerate(self.pnamen)}
        for f in fotos:
            ks = je_foto[f]
            if len(ks) == 1 and self.P.shape[1] > 1:   # einziges Gesicht im Foto: die ähnlichsten zwei Namen gelten schon
                continue
            kand = [k for k in ks if self.status(k) in (None, "spaeter")]
            if not kand:
                continue
            vergeben = {self.name_von(k) for k in ks if self.name_von(k)}
            paare = sorted(((self.P[k, j], k, j) for k in kand for j in top[k]), reverse=True)
            fertig = {}
            for s, k, j in paare:
                if k in fertig or self.pnamen[j] in vergeben:
                    continue
                fertig[k] = j; vergeben.add(self.pnamen[j])
            for k in kand:
                j = fertig.get(k)
                if j is None:
                    self.s1[k] = min(self.s1[k], self.unsicher - 0.01)
                    continue
                zeile = self.P[k].copy(); zeile[j] = -9
                for nm in vergeben - {self.pnamen[j]}:
                    if nm in pidx:
                        zeile[pidx[nm]] = -9
                j2 = int(np.argmax(zeile))
                self.p1[k], self.s1[k] = self.pnamen[j], self.P[k, j]
                if zeile[j2] <= -9:
                    # Schritt 186: kein anderer Name mehr frei - vorher war dann s2 = s1, der Vorschlag nie „sicher“.
                    # Schritt 193 (Code-Prüfung): -1 nur, wenn es wirklich nur EINEN bekannten Namen gibt (z. B. ein
                    # Haustier). Sind die übrigen Namen im Foto nur (vorläufig) anderen Funden zugeteilt, zählt der
                    # beste davon als Zweiter - sonst wurde ein zweideutiger Fund „sicher“ für den falschen Namen.
                    if self.P.shape[1] > 1:
                        z2 = self.P[k].copy(); z2[j] = -9
                        j3 = int(np.argmax(z2))
                        self.p2[k], self.s2[k] = self.pnamen[j3], self.P[k, j3]
                    else:
                        # Schritt 199 (Nutzerentscheid 29.11.2026 nach der Code-Prüfung): mit nur EINEM gelernten
                        # Namen fehlt der Vergleich - höchstens „bitte prüfen“, nie „sicher“ (sonst wurde z. B. jedes
                        # fremde Kind ab 0,60 „sicher“ der ersten benannten Person zugeordnet)
                        self.p2[k], self.s2[k] = "", self.s1[k]
                else:
                    self.p2[k], self.s2[k] = self.pnamen[j2], self.P[k, j2]
                # Schritt 194 (Nutzer: „Ich verstehe diesen Vorschlag nicht“ – ein im Foto schon vergebener Name war viel
                # ähnlicher als der vorgeschlagene Ersatzname): ist der Fund einem im Foto schon VERGEBENEN Namen
                # deutlich ähnlicher, keinen Ersatznamen vorschlagen (meist derselbe Hund doppelt erkannt) - der Fund
                # kommt zu den Unbekannten, mit Hinweis
                bester = int(top[k][0])
                if self.DOPPELT is not None and self.pnamen[bester] != self.pnamen[j] and \
                        self.pnamen[bester] in vergeben and self.P[k, bester] - self.P[k, j] >= self.DOPPELT:
                    self.doppelt[k] = (str(self.pnamen[bester]), float(self.P[k, bester]))
                    self.s1[k] = min(self.s1[k], self.unsicher - 0.01)

    def stufe(self, k):
        if self.s1[k] >= self.sicher and self.s1[k] - self.s2[k] >= ABSTAND:
            return "hoch"
        return "mittel" if self.s1[k] >= self.unsicher else "keine"

    def aehnlichste(self, ks, n=3):
        if not self.P.shape[1]:
            return []
        werte = self.P[ks].mean(axis=0)
        return [(str(self.pnamen[j]), float(werte[j])) for j in np.argsort(-werte)[:n]]

    PRUEF = PRUEF_ABSTAND                # Schritt 193: TierVorschlaege nimmt seinen eigenen Abstand
    DOPPELT = None                       # Schritt 194: nur bei Tieren (Doppelfunde) - Gesichter unverändert
    # Schritt 215 (Regel 8): Art für die Texte in sprachen\<kürzel>\gesichter.json („personen“ bzw. „tiere“) - je Art
    # eigene Gruppentitel („Kein Gesicht“/„Kein Tier“) und Rückgängig-Texte; vorher tauschte ft_tiere den deutschen Titel
    ART = "personen"

    def art_text(self, bereich, schl, **werte):
        """Text der Art (z. B. tiere/gruppen/kein), sonst der gemeinsame (gruppen/kein)."""
        wert = ft_sprache.eintrag("gesichter", self.ART, bereich, schl)
        if isinstance(wert, str):
            return ft_sprache.fuellen(wert, **werte)
        return ft_sprache.text("gesichter", bereich, schl, **werte)

    def rueck_text(self, eintrag):
        """Anzeigetext eines Rückgängig-Eintrags („3× Anna bestätigt“, „2× ignoriert“) - erst beim Anzeigen gebaut,
        damit er der eingestellten Sprache folgt. Ältere Einträge tragen einen fertigen „text“."""
        z = ft_zahlen.zahl
        if "aktion" not in eintrag:
            return str(eintrag.get("text", ""))
        if eintrag["aktion"] == "name":
            namen = eintrag.get("namen") or []
            liste = ", ".join(ft_sprache.text("gesichter", "rueck_teil", anzahl=z(n), name=nm) for nm, n in namen[:2]) \
                + (" …" if len(namen) > 2 else "")
            return ft_sprache.text("gesichter", "rueck_name", liste=liste)
        return ft_sprache.text("gesichter", "rueck_aktion", anzahl=z(eintrag.get("anzahl", 0)),
                               aktion=self.art_text("aktion", eintrag["aktion"]))

    def verdacht(self, k):
        name = str(self.vorh[k])
        if not self.P.shape[1]:
            return False, "", 0.0, 0.0
        j = np.where(self.pnamen == name)[0]
        if not len(j):
            # Schritt 193 (Code-Prüfung): vorhandener Name nicht unter den Vergleichsnamen (nie gelernt) - dann lässt
            # sich nichts beurteilen. Vorher galt eigen = -1: jede andere Person/jedes andere Tier ab der Sicher-Grenze
            # war „deutlich ähnlicher“, der Fund landete in „Prüfen“ und Enter benannte ihn falsch um.
            return False, "", 0.0, -1.0
        eigen = float(self.P[k, j[0]])
        top = int(np.argmax(np.where(self.pnamen == name, -9, self.P[k])))
        return (self.P[k, top] >= self.sicher and self.P[k, top] - eigen >= self.PRUEF,
                str(self.pnamen[top]), float(self.P[k, top]), eigen)

    def unbekannte_gruppieren(self, unbek):
        """Streng: ein Gesicht kommt nur in eine Gruppe, wenn es den MEISTEN darin ähnelt (keine Ketten)."""
        if not unbek:
            return []
        merker = (self.gruppe_grenze, tuple(unbek))    # Schritt 579: dieselben Unbekannten - dieselben Gruppen
        if getattr(self, "_gruppen_merker", (None,))[0] == merker:
            return [list(g) for g in self._gruppen_merker[1]]
        unbek = np.array(unbek)
        S = self.v[unbek] @ self.v[unbek].T
        np.fill_diagonal(S, -1)
        T = self.gruppe_grenze
        frei = np.ones(len(unbek), bool)
        gruppen = []
        for s in np.argsort(-(S >= T).sum(1)):
            if not frei[s]:
                continue
            frei[s] = False
            g, fotos = [s], {self.foto[unbek[s]]}
            nah = np.nonzero(S[s] >= T)[0]
            for j in nah[np.argsort(-S[s][nah])]:
                if not frei[j] or self.foto[unbek[j]] in fotos:
                    continue
                sim = S[j, g]
                if sim.mean() >= T * 0.9 and (sim >= T - 0.1).mean() >= 0.6:
                    g.append(j); frei[j] = False; fotos.add(self.foto[unbek[j]])
            gruppen.append([int(unbek[x]) for x in g])
        self._gruppen_merker = merker, [list(g) for g in gruppen]
        return gruppen

    def gruppen(self):
        """[(schlüssel, titel, [k])] - k = Position (nicht id)."""
        n = len(self.ids)
        offen = [k for k in range(n) if self.status(k) is None]
        vors, unbek = collections.defaultdict(list), []
        for k in offen:
            (vors[str(self.p1[k])] if self.stufe(k) != "keine" else unbek).append(k)
        erg = [(("v", nm), nm, sorted(ks, key=lambda k: (self.stufe(k) != "hoch", -self.s1[k])))
               for nm, ks in sorted(vors.items(), key=lambda x: (-len(x[1]), x[0].lower()))]
        haufen = self.unbekannte_gruppieren(unbek)
        for z, h in enumerate(sorted([h for h in haufen if len(h) > 1], key=len, reverse=True), 1):
            erg.append((("u", z), self.art_text("gruppen", "unbekannt", nr=z), h))
        einzeln = [h[0] for h in haufen if len(h) == 1]
        if einzeln:
            erg.append((("e",), self.art_text("gruppen", "einzelne"), einzeln))
        vorhanden = [k for k in range(n) if self.status(k) == "vorhanden"]
        # Schritt 199 (Code-Prüfung): mit „B“ behaltene Namen gehören auch in ihre Namensgruppe - vorher standen sie in
        # keiner Gruppe mehr
        behalten = [k for k in range(n) if self.status(k) == "behalten" and self.vorh[k]]
        if vorhanden or behalten:
            pruefen = [k for k in vorhanden if self.verdacht(k)[0]]
            if pruefen:                                # Schritt 199 (Nutzer 29.11.2026): „Prüfen (0)“ nicht zeigen
                erg.append((("pruefen",), self.art_text("gruppen", "pruefen"), pruefen))
            # Schritt 190 (Nutzer 28.11.2026: „Werden links die Tiere nicht beim Namen aufgelistet?“ – „bei den
            # Gesichtern bitte auch so“): je vorhandenem Namen eine eigene Gruppe statt EINER Gruppe „Vorhanden“
            je_name = collections.defaultdict(list)
            for k in sorted(vorhanden + behalten):
                je_name[str(self.vorh[k])].append(k)
            for nm in sorted(je_name, key=str.lower):
                erg.append((("vorhanden", nm), nm, je_name[nm]))
        for a in ("spaeter", "name", "ignoriert", "kein"):
            erg.append(((a,), self.art_text("gruppen", a), sorted(self.pos[i] for i, e in self.od.entsch.items()
                                            if e["a"] == a and i in self.pos)))
        return erg

    # ---- Entscheidungen
    def setze(self, ks, aktion, name=None):
        ids = [self.ids[k] for k in ks]
        if aktion == "name":
            zaehl = collections.Counter(name[k] if isinstance(name, dict) else name for k in ks)
            eintrag = {"aktion": "name", "namen": [[n, z] for n, z in zaehl.most_common()]}
        else:
            eintrag = {"aktion": aktion, "anzahl": len(ks)}
        # Schritt 215: gespeichert werden Aktion und Zahlen, nicht der Anzeigetext (rueck_text baut ihn)
        self.od.rueck.append(dict(eintrag, alt={i: self.od.entsch.get(i) for i in ids}))
        for k, i in zip(ks, ids):
            if aktion == "offen":
                self.od.entsch.pop(i, None)
            elif aktion == "name":
                self.od.entsch[i] = {"a": "name", "n": name[k] if isinstance(name, dict) else name}
            else:
                self.od.entsch[i] = {"a": aktion}
        self.od.speichere_entscheidungen()
        self.berechne()

    def rueckgaengig(self):
        if not self.od.rueck:
            return False
        for i, alt in self.od.rueck.pop()["alt"].items():
            if alt is None:
                self.od.entsch.pop(i, None)
            else:
                self.od.entsch[i] = alt
        self.od.speichere_entscheidungen()
        self.berechne()
        return True

    def offen_zahl(self):
        ks = [k for k in range(len(self.ids)) if self.status(k) in (None, "spaeter")]
        return len(ks), len({self.foto[k] for k in ks})

    def zu_schreiben(self):
        return [i for i, e in self.od.entsch.items() if e["a"] == "name" and i in self.pos]


# ------------------------------------------------------------------ Schreiben
def _struktur(text):
    """Wert für ExifTool-Strukturen maskieren: , ] } und | brauchen ein vorangestelltes | (ExifTool-Doku).
    Schritt 268: auch [ und { (am Anfang eines Werts als Struktur gelesen; maskiert schadet es nirgends)."""
    return re.sub(r"([,\[\]{}|])", r"|\1", str(text))


def _gueltige_masse(dim):
    """Schritt 268: AppliedToDimensions aus dem Foto (evtl. fremd/kaputt) nur übernehmen, wenn W und H ganze positive
    Zahlen sind - sonst {} (dann werden die Rohmaße des Bildes gelesen). Nie Fremdtext in die Struktur einbauen."""
    if not isinstance(dim, dict):
        return {}
    try:
        w, h = int(str(dim.get("W")).strip()), int(str(dim.get("H")).strip())
    except (TypeError, ValueError):
        return {}
    return {"W": w, "H": h, "Unit": "pixel"} if w > 0 and h > 0 else {}


def _protokoll_fuer(pfad):
    """KI-Protokoll des Fotos (nächstes in den Elternordnern) und sein Eintrag - damit „Lauf rückgängig“ den
    Eintrag unverändert zurückschreibt statt ihn zu löschen."""
    ordner = os.path.dirname(os.path.abspath(pfad))
    while True:
        p = ft_zahlen.ki_datei(ordner)
        # Schritt 137: auch ein offenes Journal zählt (nach Abbruch/Tag-Editor) - vorher wurde nur die JSON gelesen
        # und ein veralteter Eintrag gesichert; „Lauf rückgängig“ setzte das Protokoll dann falsch zurück
        if os.path.isfile(p) or os.path.isfile(ft_protokoll.journal_pfad(p)):
            schl = os.path.normcase(os.path.relpath(pfad, ordner))
            try:
                # Schritt 493 (Code-Prüfung): beim Schreiben vieler Namen das Protokoll nur einmal laden (bei großen
                # Protokollen dauerte das Laden je Foto) - PROTOKOLL_MERKER gilt nur während schreibe_namen
                if PROTOKOLL_MERKER is None:
                    daten = ft_protokoll.lade_ki_protokoll(p)
                else:
                    if p not in PROTOKOLL_MERKER:
                        PROTOKOLL_MERKER[p] = ft_protokoll.lade_ki_protokoll(p)
                    daten = PROTOKOLL_MERKER[p]
                eintrag = daten.get(schl)
            except (OSError, ValueError):
                eintrag = None
            return p, schl, eintrag
        eltern = os.path.dirname(ordner)
        if eltern == ordner:
            return None, None, None
        ordner = eltern


PROTOKOLL_MERKER = None                  # Schritt 493: {Protokollpfad: Inhalt}, nur während Namen geschrieben werden


def schreibe_namen(od, vs, fortschritt=print, abbruch=lambda: E.ABBRUCH_ANGEFORDERT):
    """Alle bestätigten Namen eines Ordners in die Fotos schreiben (wie digiKam). Gibt (ok, fehler) zurück.
    Schritt 120: „Stoppen“ wirkt vor dem nächsten Foto - bereits geschriebene bleiben, die übrigen bleiben bestätigt
    (Entscheidungen gespeichert) und lassen sich später schreiben."""
    ids = vs.zu_schreiben()
    nach_foto = collections.defaultdict(list)
    for i in ids:
        nach_foto[od.g[i]["rel"]].append(i)
    if not nach_foto:
        return 0, 0
    # Schritt 107: schreibt immer in die Fotos - auch wenn im Reiter „Fotos taggen“ Vergleich/Analyse gewählt ist
    ft_sicherung.starte_lauf_sicherung(ft_sicherung.MODELL_GESICHTER, schreibt_immer=True,
                                       art=ft_sicherung.ART_GESICHTER)
    global PROTOKOLL_MERKER
    PROTOKOLL_MERKER = {}                              # Schritt 493
    ok = fehler = 0
    gelernt = []
    z = ft_zahlen.zahl
    try:
        for nr, (rel, gids) in enumerate(sorted(nach_foto.items()), 1):
            E.pause_abwarten()                                 # Schritt 547: ❚❚ Pause auch beim Schreiben
            if abbruch():
                fortschritt(_er_text("schreiben_gestoppt", ok=_er_text("fotos", anzahl=ok),
                                     rest=_er_text("schreiben_gestoppt_rest", anzahl=len(nach_foto) - nr + 1)))
                break
            pfad = od.voll(rel)
            stand = {"gesichert": False, "schreibt": False}
            try:
                _schreibe_foto(pfad, [(od.g[i], od.entsch[i]["n"]) for i in gids], stand)
                for i in gids:
                    od.g[i]["name"] = od.entsch.pop(i)["n"]
                    gelernt.append((pfad, od.g[i]["name"], od.g[i]["v"]))
                if od.fotos[rel].get("mtime") is not None:     # Schritt 199: „neu untersuchen“ bleibt stehen
                    od.fotos[rel]["mtime"] = round(os.path.getmtime(pfad), 2)
                ok += 1
                ft_ausgabe.melde(fortschritt, ft_sprache.text("erkennung", "schreibzeile", "namen", nr=z(nr),
                                 gesamt=z(len(nach_foto)), pfad=rel, namen=", ".join(od.g[i]["name"] for i in gids)),
                                 art="bild", nr=nr, gesamt=len(nach_foto))
            except Exception as e:
                fehler += 1
                # Schritt 107 (wie der Kern, Schritt 29): Sicherung nur verwerfen, wenn sie für DIESES Foto angelegt
                # wurde und ExifTool noch nicht losgeschrieben hat. Scheitert das Schreiben selbst (z. B. Zeitlimit),
                # ist nicht sicher, dass das Foto unversehrt ist - dann bleibt die Sicherung.
                if stand["gesichert"] and not stand["schreibt"] and ft_sicherung.LAUF:
                    ft_sicherung.verwirf_lauf_sicherung(pfad)
                ft_ausgabe.melde(fortschritt, ft_sprache.text("erkennung", "schreibzeile", "fehler", nr=z(nr),
                                 gesamt=z(len(nach_foto)), pfad=rel, fehler=e),
                                 art="bild", nr=nr, gesamt=len(nach_foto), stufe="fehler")
                if isinstance(e, ft_sicherung.SicherungPlatzFehlt):      # Schritt 393: die übrigen gar nicht versuchen
                    fehler += len(nach_foto) - nr
                    break
    finally:
        PROTOKOLL_MERKER = None
        ft_sicherung.beende_lauf_sicherung()
        od.rueck = []                                  # Entscheidungen sind jetzt in den Fotos
        od.speichere()
        if gelernt:
            sammlung_ergaenzen(gelernt)
    return ok, fehler


def _schreibe_foto(pfad, neu, stand=None):
    """neu = [(gesicht, name)]: Rahmen ergänzen oder (bei vorhandenem Rahmen) umbenennen, Personen-Tags anpassen.
    stand (dict): bekommt "gesichert" (Lauf-Sicherung angelegt) und "schreibt" (ExifTool schreibt) - für die
    Fehlerbehandlung in schreibe_namen."""
    stand = {} if stand is None else stand
    # Schritt 193 (Code-Prüfung): JSONQ - zahlenartige Schlagwörter („24.10“) kommen als Text und werden beim
    # Neuschreiben nicht mehr verändert (Rahmenwerte werden ohnehin per float() gelesen)
    res = ft_exiftool.run_exiftool(["-j", "-n", "-struct", "-api", "StructFormat=JSONQ", "-XMP-mwg-rs:RegionInfo",
                                    "-Orientation", "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
                                    "-XMP-microsoft:LastKeywordXMP", "-XMP-mediapro:CatalogSets", "-XMP:Subject",
                                    "-IPTC:Keywords", ft_exiftool.IPTC_ANGABE, pfad])
    try:
        meta = ft_exiftool.iptc_texte_lesen(json.loads(res.stdout)[0])          # Schritt 568
    except (ValueError, IndexError, TypeError) as e:     # Schritt 375 (externe Prüfung): leere/abgeschnittene Antwort
        raise RuntimeError(_er_text("unvollstaendig", fehler=e))
    o = int(meta.get("Orientation") or 1)
    ri = meta.get("RegionInfo") or {}
    liste = ri.get("RegionList") or []
    liste = [dict(r) for r in (liste if isinstance(liste, list) else [liste])]
    dim = _gueltige_masse(ri.get("AppliedToDimensions"))   # Schritt 268: fremde Werte nur als ganze Zahlen
    alte_namen = collections.Counter(r.get("Name") for r in liste if r.get("Name"))
    for g, name in neu:
        W, H = g["groesse"]
        k = None
        for j, r in enumerate(liste):                  # vorhandener Rahmen an derselben Stelle -> umbenennen
            a = r.get("Area") or {}
            if r.get("Type", "Face") == "Face" and a.get("Unit", "normalized") == "normalized" and \
                    iou(mwg_zu_box(a, W, H, o), g["box"]) > 0.3:
                k = j
                break
        if k is not None:
            liste[k]["Name"] = name
        else:
            liste.append({"Area": dict(box_zu_mwg(g["box"], W, H, o), Unit="normalized"), "Name": name,
                          "Type": "Face"})
    if not dim:
        from PIL import Image
        with Image.open(pfad) as b:                    # Rohmaße (ohne Drehung), wie digiKam
            dim = {"W": b.size[0], "H": b.size[1], "Unit": "pixel"}
    neue_namen = collections.Counter(r.get("Name") for r in liste if r.get("Name"))
    weg = {n for n in alte_namen if n not in neue_namen}
    dazu = [n for n in neue_namen if n not in alte_namen]

    def bereich(r):
        # Schritt 493 (Code-Prüfung): auch der Durchmesser „D“ (Kreis-/Punktbereiche) und alle einfachen Angaben
        # anderer Programme am Rahmen (Rotation, FocusUsage, BarCodeValue …) bleiben - vorher gingen sie beim Schreiben
        # eines Namens verloren. Verschachteltes (Extensions) wird weiter nicht übernommen.
        a = r["Area"]
        teile = ",".join(f"{k}={_struktur(a[k])}" for k in ("X", "Y", "W", "H", "D") if k in a)
        unit = _struktur(a.get("Unit", "normalized"))
        rest = ",".join(f"{k}={_struktur(v)}" for k, v in r.items()
                        if k != "Area" and isinstance(v, (str, int, float)) and not isinstance(v, bool)
                        and re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", str(k)))
        return "{Area={" + teile + f",Unit={unit}}}" + ("," + rest if rest else "") + "}"
    mwg = ("{AppliedToDimensions={W=" + str(dim.get("W")) + ",H=" + str(dim.get("H")) + ",Unit=pixel},RegionList=["
           + ",".join(bereich(r) for r in liste) + "]}")

    def rechteck(r):
        a = r["Area"]
        x, y = float(a["X"]) - float(a["W"]) / 2, float(a["Y"]) - float(a["H"]) / 2
        return _struktur(f"{x:.6f}, {y:.6f}, {float(a['W']):.6f}, {float(a['H']):.6f}")
    mp = "{Regions=[" + ",".join("{PersonDisplayName=" + _struktur(r["Name"]) + ",Rectangle=" + rechteck(r) + "}"
                                 for r in liste if r.get("Name") and r.get("Type", "Face") == "Face") + "]}"

    def liste_von(feld):
        w = meta.get(feld)
        return [str(x) for x in (w if isinstance(w, list) else ([w] if w not in (None, "") else []))]
    # Externe Prüfung 15.12.2026 (wie ft_tiere seit Schritt 193/199): Elterntag normalisiert („Familie/Personen“ in den
    # „|“-Feldern „Familie|Personen“, leer -> „Personen“), „/“ und „|“ im Namen werden „-“ (sonst eine Unterebene)
    wurzel = "/".join(x.strip() for x in str(E.PERSONEN_ELTERNTAG or "").replace("|", "/").split("/") if x.strip()) \
        or "Personen"

    def blatt(n):
        return str(n).replace("/", "-").replace("|", "-").strip()
    weg_blatt = {blatt(n).lower() for n in weg}

    def ist_personen_pfad(teile):
        w = [x.lower() for x in wurzel.split("/")]
        return len(teile) > 1 and ([t.strip().lower() for t in teile[:len(w)]] == w and len(teile) > len(w)
                                   or ft_tags.ist_personen_zweig(teile[0]))
    # Schritt 199 (Code-Prüfung): trägt ein Haustier denselben Namen („Haustiere/Max“), bleibt er in Subject/Keywords;
    # externe Prüfung 15.12.2026: ebenso jeder andere Zweig („Pflanzen/Rose“, „Album/Rose“) - nur Personen-Pfade zählen
    fremd = {p.split(tr)[-1].strip() for f, tr in (("TagsList", "/"), ("HierarchicalSubject", "|"))
             for p in liste_von(f) if not ist_personen_pfad([x.strip() for x in p.split(tr)])}
    weg_flach = weg - fremd
    # Schritt 449: auch was nur in IPTC steht - sonst fehlte es in den neu angelegten XMP-Feldern (digiKam, Windows)
    alle_schlagwoerter = ft_tags.schlagwoerter_aus(liste_von("Subject"), liste_von("Keywords"))

    def pfade(feld, trenner):
        w = wurzel.replace("/", trenner)
        praefix = (w + trenner).lower()
        w = next((p[:len(w)] for p in liste_von(feld) if p.lower().startswith(praefix)), w)   # Schreibweise behalten
        vorhanden = liste_von(feld)
        if not vorhanden:
            # Schritt 199 (Code-Prüfung): fehlt das Feld, mit den vorhandenen Schlagwörtern anlegen - digiKam liest die
            # TagsList zuerst; stand dort NUR der Personenname, zeigte es die übrigen Tags des Fotos nicht mehr
            vorhanden = [t for t in alle_schlagwoerter if t not in weg and t not in dazu]
        # externe Prüfung 15.12.2026: alter Name auch unter „People/…“, „personen/…“ (jeder Personen-Zweig) heraus
        alt = [p for p in vorhanden if not (ist_personen_pfad([x.strip() for x in p.split(trenner)])
                                            and p.split(trenner)[-1].strip().lower() in weg_blatt)]
        schon = {x.lower() for x in alt}
        return alt + [f"{w}{trenner}{blatt(n)}" for n in dazu if f"{w}{trenner}{blatt(n)}".lower() not in schon]
    # externe Prüfung 15.12.2026: ohne Groß-/Kleinschreibung („luna“ im Foto -> kein zweites „Luna“)
    subj_klein = {x.lower() for x in alle_schlagwoerter}
    subject = [t for t in alle_schlagwoerter if t not in weg_flach] + [n for n in dazu if n.lower() not in subj_klein]
    args = ["-m", "-charset", "iptc=UTF8", "-codedcharacterset=utf8"]
    # Schritt 107 (wie schreibe_metadaten): Sicherung an, aber kein Sicherungsordner -> ExifTool legt
    # „<foto>_original“ daneben an; sonst (Lauf-Sicherung oder Sicherung aus) wird das Foto direkt ersetzt.
    if not (E.SICHERUNG_ERSTELLEN and not E.SICHERUNG_ORDNER):
        args.append("-overwrite_original")
    args.insert(0, "-P")              # Schritt 286 (Nutzer 07.12.2026): Dateidatum NIE ändern - keine Option mehr
    args += ["-XMP-mwg-rs:RegionInfo=" + mwg, "-XMP-MP:RegionInfoMP=" + mp]
    args += ft_exiftool.listen_args("XMP:TagsList", pfade("TagsList", "/"))
    args += ft_exiftool.listen_args("XMP-lr:HierarchicalSubject", pfade("HierarchicalSubject", "|"))
    args += ft_exiftool.listen_args("XMP-microsoft:LastKeywordXMP", pfade("LastKeywordXMP", "/"))
    args += ft_exiftool.listen_args("XMP-mediapro:CatalogSets", pfade("CatalogSets", "|"))
    args += ft_exiftool.listen_args("XMP:Subject", subject)
    if ft_exiftool.iptc_moeglich(pfad):
        kw_klein = {x.lower() for x in liste_von("Keywords")}
        kw = [t for t in liste_von("Keywords") if t not in weg_flach] + [n for n in dazu if n.lower() not in kw_klein]
        args += ft_exiftool.listen_args("IPTC:Keywords", ft_exiftool.iptc_liste(kw))
    # Schritt 193 (Code-Prüfung): KEIN Fotiqueta-Marker beim Schreiben von Namen (wie der Tag-Editor) - in Ordnern ohne
    # Vorgeschichte galten sonst beim nächsten Lauf alle eigenen Tags des Fotos als frühere KI-Tags und wurden ersetzt
    if E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER:
        if ft_sicherung.LAUF is None:                  # Schritt 107: nie still ohne die versprochene Sicherung schreiben
            raise RuntimeError(_er_text("lauf_sicherung"))
        p, schl, eintrag = _protokoll_fuer(pfad)
        ft_sicherung.sichere_fuer_lauf(pfad, eintrag, p, schl)
        stand["gesichert"] = True
    args.append(pfad)
    stand["schreibt"] = True
    ft_exiftool.schreibe_mit_exiftool(args, pfad)      # Zeitlimit, „_exiftool_tmp“ aufräumen, Erfolg prüfen
