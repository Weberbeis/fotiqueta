"""Fotiqueta: Problembild-Erkennung - technische Prüfung jedes Fotos vor der KI (seit Schritt 49).

- Fast schwarz, fast weiß oder einfarbig (z. B. versehentlich in der Tasche ausgelöst): Helligkeit und Streuung der
  Grauwerte. Solche Fotos werden ohne KI übersprungen und zählen nicht als KI-Fehler (kein Abbruch nach 5 in Folge).
- Völlig unscharf (Schärfe unter VOELLIG_UNSCHARF_GRENZE, z. B. Finger vor der Linse): ebenfalls ohne KI übersprungen.
- Möglicherweise unscharf: Kantenschärfe (Laplace-Filter) in 16 Kacheln; gewertet wird die zweitschärfste Kachel,
  damit ein scharfes Motiv vor glatter Wand nicht als unscharf gilt und ein einzelner Fleck nicht täuscht. Nur ein
  Hinweis - das Foto wird trotzdem getaggt (Bokeh, Nebel, Nacht und Himmel sehen für eine Messung ähnlich aus).
- Liste am Laufende: alle Fotos, die man sich ansehen sollte (Fehler, zu wenige KI-Tags, übersprungen, unscharf).
Pillow wird erst beim Prüfen geladen; lässt sich ein Bild nicht prüfen, gibt es kein Urteil (die KI entscheidet).
"""
import re
import ft_einstellungen as E
import ft_sprache                      # Schritt 226: Anzeige der Gründe (sprachen\<kürzel>\bildpruefung.json)


def _bp_text(*pfad, **werte):
    """Schritt 226 (Regel 8): Anzeige der Gründe. Die CSV-Werte (Status, Hinweis) bleiben deutsch - grund_anzeige
    übersetzt sie nur für Ausgabe und Fenster."""
    return ft_sprache.text("bildpruefung", *pfad, **werte)

GRUND = {"dunkel": "zu dunkel", "hell": "zu hell", "einfarbig": "einfarbig", "voellig_unscharf": "völlig unscharf"}
UNSCHARF_TEXT = "möglicherweise unscharf"
KACHELN = 4                                    # 4 x 4 Kacheln


def pruefe_bild(pfad):
    """Messwerte und Urteil zu einem Foto, oder None, wenn es sich nicht prüfen lässt.
    {"art": None | "dunkel" | "hell" | "einfarbig", "unscharf": bool, "helligkeit", "streuung", "schaerfe"}"""
    try:
        from PIL import Image, ImageFilter, ImageStat
        kante = int(E.PRUEF_KANTE)
        with Image.open(pfad) as img:
            img.draft("L", (2 * kante, 2 * kante))     # JPEG: verkleinert dekodieren (schnell)
            grau = img.convert("L")
        grau.thumbnail((kante, kante))
        stat = ImageStat.Stat(grau)
        helligkeit, streuung = stat.mean[0], stat.stddev[0]
        laplace = grau.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
        w, h = laplace.size
        if w >= 8 * KACHELN and h >= 8 * KACHELN:
            werte = sorted((ImageStat.Stat(laplace.crop((x * w // KACHELN + 2, y * h // KACHELN + 2,
                                                         (x + 1) * w // KACHELN - 2, (y + 1) * h // KACHELN - 2))).var[0]
                            for x in range(KACHELN) for y in range(KACHELN)), reverse=True)
            schaerfe = werte[1]
        else:
            schaerfe = ImageStat.Stat(laplace).var[0]
    except Exception:
        return None
    art = None
    if helligkeit < E.DUNKEL_HELLIGKEIT and streuung < E.FLAU_STREUUNG:
        art = "dunkel"
    elif helligkeit > E.HELL_HELLIGKEIT and streuung < E.FLAU_STREUUNG:
        art = "hell"
    elif streuung < E.EINFARBIG_STREUUNG:
        art = "einfarbig"
    elif E.VOELLIG_UNSCHARF_GRENZE and schaerfe < E.VOELLIG_UNSCHARF_GRENZE:
        art = "voellig_unscharf"                   # nichts mehr zu erkennen - die KI würde nur "Abstrakt, Farbe" raten
    unscharf = art is None and bool(E.UNSCHAERFE_GRENZE) and schaerfe < E.UNSCHAERFE_GRENZE
    return {"art": art, "unscharf": unscharf, "helligkeit": helligkeit, "streuung": streuung, "schaerfe": schaerfe}


def messwerte_text(pruefung):
    return (f"Helligkeit {pruefung['helligkeit']:.0f}, Streuung {pruefung['streuung']:.0f}, "
            f"Schärfe {pruefung['schaerfe']:.0f}")


def unscharf_hinweis(pruefung):
    return f"{UNSCHARF_TEXT} (Schärfe {pruefung['schaerfe']:.0f}, Grenze {E.UNSCHAERFE_GRENZE})"


# Schritt 330: Foto mit zu wenigen KI-Tags, trotzdem geschrieben (Hinweis im CSV, fest deutsch)
WENIGE_TEXT = "zu wenige KI-Tags geschrieben"


def wenige_hinweis(anzahl, mindestens):
    return f"{WENIGE_TEXT} ({anzahl}, mindestens {mindestens})"


def grund_zum_ansehen(zeile):
    """Grund, warum man sich das Foto ansehen sollte - oder None. zeile = CSV-Zeile eines Fotos."""
    status = zeile.get("Status") or ""
    if status.startswith("Fehler"):
        return status if len(status) <= 90 else status[:87] + "..."
    if status.startswith("Übersprungen (zu wenige KI-Tags") or \
            any(status == f"Übersprungen ({g})" for g in GRUND.values()):
        return status
    if WENIGE_TEXT in (zeile.get("Hinweis") or ""):                 # Schritt 330: vor „unscharf“ (der wichtigere Grund)
        return WENIGE_TEXT
    if UNSCHARF_TEXT in (zeile.get("Hinweis") or ""):
        return UNSCHARF_TEXT
    if "fast nur Hauptkategorien (auch nach Nachfrage)" in (zeile.get("Hinweis") or ""):   # Schritt 67
        return "KI nennt fast nur Hauptkategorien"
    return None


def grund_text(art):
    """Grund eines Problembilds („dunkel“ …) in der Programmsprache (für die Ausgabe je Foto)."""
    return _bp_text("gruende", art, ersatz=GRUND.get(art, art))


def grund_anzeige(grund):
    """Schritt 226: einen gespeicherten (deutschen) Grund aus CSV/Problemfotos in der Programmsprache anzeigen -
    Unbekanntes bleibt, wie es ist."""
    grund = grund or ""
    m = re.fullmatch(r"Übersprungen \(zu wenige KI-Tags: (\d+), mindestens (\d+)\)", grund)
    if m:
        return _bp_text("zu_wenige", anzahl=m.group(1), mindestens=m.group(2))
    for art, text in GRUND.items():
        if grund == f"Übersprungen ({text})":
            return _bp_text("uebersprungen", grund=grund_text(art))
        if grund == text:
            return grund_text(art)
    if grund == UNSCHARF_TEXT:
        return _bp_text("unscharf")
    if grund == WENIGE_TEXT:
        return _bp_text("wenige_geschrieben")
    if grund == "KI nennt fast nur Hauptkategorien":
        return _bp_text("nur_kategorien")
    m = re.match(r"(Fehler [^:]+): (.*)", grund, re.S)
    if m:
        status = ft_sprache.text("kern", "status", m.group(1), ersatz=m.group(1))
        return _bp_text("fehler", status=status, text=m.group(2))
    return grund


def liste_zum_ansehen(zeilen, mit_stufe=False):
    """Zeilen für die Liste am Laufende: ["Ordner\\datei.jpg  -  Grund", ...]. Schritt 235 (Code-Prüfung): mit_stufe
    liefert (Text, Stufe) - Fehler rot, sonst orange (die Farbe kommt seit Schritt 228 nur noch aus der Kennung)."""
    liste = []
    for z in zeilen:
        grund = grund_zum_ansehen(z)
        if grund:
            ordner = z.get("Ordner") or "."
            name = z.get("Dateiname") or ""
            text = f"{name if ordner == '.' else ordner + chr(92) + name}  -  {grund_anzeige(grund)}"
            liste.append((text, "fehler" if grund.startswith("Fehler") else "warnung") if mit_stufe else text)
    return liste
