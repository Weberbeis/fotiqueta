"""Foto-Tagger: Ortsauflösung über OpenStreetMap (GPS -> Ort).

Teil des Kerns (Foto_tagger_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import re
import time
from geopy.geocoders import Nominatim
import ft_einstellungen as E


def programm_kennung():
    """User-Agent für Nominatim: 'Foto-Tagger/26.11.20 (+Projektadresse)' - ohne persönliche Daten."""
    return f"Foto-Tagger/{E.VERSION}" + (f" (+{E.PROJEKT_URL})" if E.PROJEKT_URL else "")


geolocator = Nominatim(user_agent=programm_kennung(), timeout=10)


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


def ermittle_ortsdaten(lat, lon):
    global geo_fehler_folge, geo_abgeschaltet
    if lat is None or lon is None or geo_abgeschaltet:
        return None
    key = (round(float(lat), 3), round(float(lon), 3))
    if key in geo_cache:
        return geo_cache[key]

    for versuch in range(3):
        try:
            time.sleep(1.1)  # OSM-Limit: max. 1 Anfrage/Sekunde
            location = geolocator.reverse((lat, lon), language="de", exactly_one=True)
            geo_fehler_folge = 0   # Dienst hat geantwortet
            if not location:
                geo_cache[key] = None
                return None
            adr = location.raw.get("address", {})
            # Gemeinde vor Weiler/Hof: Gemeindename statt Name eines einzelnen Hofs (v15)
            ort = (adr.get("city") or adr.get("town") or adr.get("village")
                   or adr.get("municipality") or adr.get("hamlet") or adr.get("suburb") or "")
            ergebnis = {"ort": bereinige_ortsname(ort), "bundesland": bereinige_ortsname(adr.get("state") or ""),
                        "land": adr.get("country") or ""}
            geo_cache[key] = ergebnis
            return ergebnis
        except Exception as e:
            print(f"   [Hinweis] Ortsauflösung Versuch {versuch + 1}/3 fehlgeschlagen: {e}")
            if any(w in type(e).__name__ for w in ("RateLimit", "Quota", "Insufficient")):
                break   # gesperrt/gedrosselt: Wiederholen verschlimmert es nur
            time.sleep(3)
    geo_fehler_folge += 1
    if E.GEO_MAX_FEHLER and geo_fehler_folge >= E.GEO_MAX_FEHLER:
        geo_abgeschaltet = True
        print(f"[Warnung] Nominatim antwortet bei {geo_fehler_folge} Bildern in Folge nicht - "
              f"Ortsauflösung wird für den Rest dieses Laufs abgeschaltet. Vorhandene Ortstags bleiben erhalten.")
    return None
