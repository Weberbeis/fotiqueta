"""Fotiqueta: Ortsauflösung über OpenStreetMap (GPS -> Ort).

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import re
import time
from geopy.geocoders import Nominatim
import ft_einstellungen as E
import ft_inhalt                       # Schritt 238: Ortsnamen in der Sprache der Tags
import ft_zahlen
import ft_sprache                      # Schritt 226: Anzeige aus sprachen\<kürzel>\ort.json (Regel 8)
import ft_ausgabe                     # Schritt 228: Hinweise mit Kennung (Farbe) statt Wort-Erkennung


def _ot_text(*pfad, **werte):
    """Schritt 226 (Regel 8): Anzeigetexte der Ortsauflösung (ort.json). CSV-Werte (Ortsdaten_Status) bleiben deutsch."""
    return ft_sprache.text("ort", *pfad, **werte)


def programm_kennung():
    """User-Agent für Nominatim: 'Fotiqueta/26.11.20 (+Projektadresse)' - ohne persönliche Daten."""
    return f"Fotiqueta/{E.VERSION}" + (f" (+{E.PROJEKT_URL})" if E.PROJEKT_URL else "")


geolocator = Nominatim(user_agent=programm_kennung(), timeout=10)
_letzte_anfrage = [0.0]          # externe Prüfung 15.12.2026: Zeitpunkt der letzten OSM-Anfrage (monotone Uhr)
OSM_ABSTAND = 1.1                # Sekunden zwischen zwei Anfragen (OSM: höchstens 1 je Sekunde)


geo_cache = {}


geo_fehler_folge = 0       # Bilder in Folge, bei denen Nominatim nicht geantwortet hat


geo_abgeschaltet = False   # True = Ortsauflösung für den Rest des Laufs aus


# ----------------------------------------------------------------------------
# Ort
# ----------------------------------------------------------------------------
def bereinige_ortsname(name):
    """Entfernt Verwaltungs-Vorsilben ('Parroquia San José' -> 'San José'). Nur ganze Wörter am Anfang;
    bleibt danach nichts übrig, bleibt der Name unverändert."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    for vorsilbe in E.ORTSNAMEN_VORSILBEN_ENTFERNEN or []:
        v = str(vorsilbe).strip()
        if v and name.lower().startswith(v.lower() + " ") and name[len(v):].strip():
            name = name[len(v):].strip()
    return name


def ist_gps_platzhalter(lat, lon):
    """Schritt 139: GPS 0, 0 ist ein Platzhalter (Messenger/Apps tragen ihn statt echter Koordinaten ein - der
    Nullpunkt liegt im Atlantik). Solche Fotos gelten als „ohne GPS“, es geht keine Anfrage an OpenStreetMap."""
    try:
        return abs(float(lat)) < 1e-6 and abs(float(lon)) < 1e-6
    except (TypeError, ValueError):
        return False


# Schritt 139: warum ermittle_ortsdaten() None lieferte - "kein Ort" (OpenStreetMap hat geantwortet, kennt dort aber
# keinen Ort) oder "keine Antwort" (Dienst nicht erreichbar/Fehler). Vorher sah beides gleich aus.
letzte_ursache = ""


def osm_sprache():
    """Schritt 238: Sprache der Ortsnamen = Sprache der Tags („Wien“ / „Vienna“ / „Viena“) - inhalt\\<kürzel>\\
    allgemein.json „openstreetmap“; sonst Deutsch."""
    wert = ft_inhalt.eintrag("allgemein", "openstreetmap")
    return wert if isinstance(wert, str) and wert else ft_inhalt.RUECKFALL


def ermittle_ortsdaten(lat, lon):
    global geo_fehler_folge, geo_abgeschaltet, letzte_ursache
    letzte_ursache = "keine Antwort"
    if lat is None or lon is None or geo_abgeschaltet:
        return None
    sprache = osm_sprache()
    key = (round(float(lat), 3), round(float(lon), 3), sprache)      # Schritt 238: je Sprache eigene Ortsnamen
    if key in geo_cache:
        letzte_ursache = "" if geo_cache[key] else "kein Ort"
        return geo_cache[key]

    for versuch in range(3):
        try:
            # OSM-Limit: max. 1 Anfrage/Sekunde - externe Prüfung 15.12.2026: nur die Restzeit warten (vorher immer
            # 1,1 s, auch wenn die KI dazwischen schon Sekunden brauchte - bei 500 GPS-Fotos ~10 min verschenkt)
            rest = OSM_ABSTAND - (time.monotonic() - _letzte_anfrage[0])
            if rest > 0:
                time.sleep(rest)
            _letzte_anfrage[0] = time.monotonic()
            location = geolocator.reverse((lat, lon), language=sprache, exactly_one=True)
            geo_fehler_folge = 0   # Dienst hat geantwortet
            if not location:
                geo_cache[key] = None
                letzte_ursache = "kein Ort"
                return None
            adr = location.raw.get("address", {})
            # Gemeinde vor Weiler/Hof: Gemeindename statt Name eines einzelnen Hofs (v15)
            ort = (adr.get("city") or adr.get("town") or adr.get("village")
                   or adr.get("municipality") or adr.get("hamlet") or adr.get("suburb") or "")
            ergebnis = {"ort": bereinige_ortsname(ort), "bundesland": bereinige_ortsname(adr.get("state") or ""),
                        "land": adr.get("country") or ""}
            geo_cache[key] = ergebnis
            letzte_ursache = ""
            return ergebnis
        except Exception as e:
            ft_ausgabe.zeile(_ot_text("versuch", nr=versuch + 1, fehler=e), stufe="warnung")
            if any(w in type(e).__name__ for w in ("RateLimit", "Quota", "Insufficient")):
                break   # gesperrt/gedrosselt: Wiederholen verschlimmert es nur
            time.sleep(3)
    geo_fehler_folge += 1
    if E.GEO_MAX_FEHLER and geo_fehler_folge >= E.GEO_MAX_FEHLER:
        geo_abgeschaltet = True
        ft_ausgabe.zeile(_ot_text("abgeschaltet", anzahl=ft_zahlen.zahl(geo_fehler_folge)), stufe="warnung")
    return None


ORT_AUS_ORDNER = "Ort aus Ordner-Angaben"          # Schritt 114: Ortsdaten_Status, wenn der Ort aus der Ordner-Datei kommt


def ort_zusatz_anzeige(status, ortsdaten):
    """Schritt 112: eindeutiger Zusatz für die Ausgabezeile je Foto - der Nutzer muss sehen, ob das FOTO keine
    Koordinaten hat oder die Ortsauflösung ABGESCHALTET ist (beides sah vorher gleich aus: kein Zusatz)."""
    if ortsdaten and any(ortsdaten.get(k) for k in ("ort", "bundesland", "land")):
        text = ", ".join(ortsdaten[k] for k in ("ort", "land") if ortsdaten.get(k)) or ortsdaten.get("bundesland", "")
        return _ot_text("zusatz", "ort", ort=text) + (_ot_text("zusatz", "ordner") if status == ORT_AUS_ORDNER else "")
    # Schritt 226: Schlüssel = deutscher CSV-Wert (Regel 8), angezeigt in der Programmsprache
    schl = {"kein GPS im Foto": "ohne_gps", "Ortsauflösung aus": "aus", "ohne Ergebnis": "keine_antwort",
            "kein Ort gefunden": "kein_ort",                                                # Schritt 139
            "abgeschaltet nach Fehlern": "nach_fehlern"}.get(status)
    return _ot_text("zusatz", schl) if schl else ""


def ort_zusammenfassung(zeilen):
    """Schritt 83: Zeile für das Laufende - wie viele bearbeitete Fotos GPS-Koordinaten hatten und wie viele Orte
    ermittelt wurden. Ohne GPS in den Fotos sah ein Lauf sonst aus, als sei die Ortsauflösung kaputt."""
    if E.NUR_ANALYSIEREN:
        return ""
    bearbeitet = [z for z in zeilen if not str(z.get("Status", "")).startswith(("Übersprungen", "Fehler"))]
    if not bearbeitet:
        return ""
    n = ft_zahlen.zahl
    mit_gps = [z for z in bearbeitet if z.get("GPS_Koordinaten")]
    Z = "zusammenfassung"
    text = _ot_text(Z, "gps", mit_gps=n(len(mit_gps)), bearbeitet=n(len(bearbeitet)))
    aus_ordner = sum(1 for z in bearbeitet if z.get("Ortsdaten_Status") == ORT_AUS_ORDNER)      # Schritt 114
    ordner_text = _ot_text(Z, "ordner", anzahl=aus_ordner) if aus_ordner else ""
    aus_text = _ot_text(Z, "auch_aus") if not E.GPS_ZU_ORT_AUFLOESEN else ""     # Schritt 112: immer nennen, wenn aus
    if not mit_gps:
        return text + ordner_text + _ot_text(Z, "ohne_gps") + aus_text
    if not E.GPS_ZU_ORT_AUFLOESEN:
        return text + ordner_text + _ot_text(Z, "aus")
    orte = sum(1 for z in mit_gps if z.get("Ermittelter_Ort") or z.get("Ermitteltes_Land"))
    text += _ot_text(Z, "ermittelt", anzahl=n(orte)) + ordner_text
    if geo_abgeschaltet:
        text += _ot_text(Z, "nach_fehlern")
    return text + "."
