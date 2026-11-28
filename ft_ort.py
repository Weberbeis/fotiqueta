"""Fotiqueta: Ortsauflösung über OpenStreetMap (GPS -> Ort).

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import re
import time
from geopy.geocoders import Nominatim
import ft_einstellungen as E
import ft_zahlen


def programm_kennung():
    """User-Agent für Nominatim: 'Fotiqueta/26.11.20 (+Projektadresse)' - ohne persönliche Daten."""
    return f"Fotiqueta/{E.VERSION}" + (f" (+{E.PROJEKT_URL})" if E.PROJEKT_URL else "")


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


def ermittle_ortsdaten(lat, lon):
    global geo_fehler_folge, geo_abgeschaltet, letzte_ursache
    letzte_ursache = "keine Antwort"
    if lat is None or lon is None or geo_abgeschaltet:
        return None
    key = (round(float(lat), 3), round(float(lon), 3))
    if key in geo_cache:
        letzte_ursache = "" if geo_cache[key] else "kein Ort"
        return geo_cache[key]

    for versuch in range(3):
        try:
            time.sleep(1.1)  # OSM-Limit: max. 1 Anfrage/Sekunde
            location = geolocator.reverse((lat, lon), language="de", exactly_one=True)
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


ORT_AUS_ORDNER = "Ort aus Ordner-Angaben"          # Schritt 114: Ortsdaten_Status, wenn der Ort aus der Ordner-Datei kommt


def ort_zusatz_anzeige(status, ortsdaten):
    """Schritt 112: eindeutiger Zusatz für die Ausgabezeile je Foto - der Nutzer muss sehen, ob das FOTO keine
    Koordinaten hat oder die Ortsauflösung ABGESCHALTET ist (beides sah vorher gleich aus: kein Zusatz)."""
    if ortsdaten and any(ortsdaten.get(k) for k in ("ort", "bundesland", "land")):
        text = ", ".join(ortsdaten[k] for k in ("ort", "land") if ortsdaten.get(k)) or ortsdaten.get("bundesland", "")
        return f" | Ort: {text}" + (" (Ordner-Angaben)" if status == ORT_AUS_ORDNER else "")
    return {"kein GPS im Foto": " | Foto ohne GPS",
            "Ortsauflösung aus": " | Ortsauflösung aus",
            "ohne Ergebnis": " | Ort: keine Antwort von OpenStreetMap",
            "kein Ort gefunden": " | Ort: OpenStreetMap kennt hier keinen Ort",          # Schritt 139
            "abgeschaltet nach Fehlern": " | Ortsauflösung nach Fehlern abgeschaltet"}.get(status, "")


def zusammenfassung(zeilen):
    """Schritt 83: Zeile für das Laufende - wie viele bearbeitete Fotos GPS-Koordinaten hatten und wie viele Orte
    ermittelt wurden. Ohne GPS in den Fotos sah ein Lauf sonst aus, als sei die Ortsauflösung kaputt."""
    if E.NUR_ANALYSIEREN:
        return ""
    bearbeitet = [z for z in zeilen if not str(z.get("Status", "")).startswith(("Übersprungen", "Fehler"))]
    if not bearbeitet:
        return ""
    n = ft_zahlen.zahl
    mit_gps = [z for z in bearbeitet if z.get("GPS_Koordinaten")]
    text = f"Ortsdaten: {n(len(mit_gps))} von {n(len(bearbeitet))} bearbeiteten Fotos mit GPS-Koordinaten"
    aus_ordner = sum(1 for z in bearbeitet if z.get("Ortsdaten_Status") == ORT_AUS_ORDNER)      # Schritt 114
    ordner_text = f"; {n(aus_ordner)} Foto(s) mit Ort aus den Ordner-Angaben" if aus_ordner else ""
    aus_text = " Die Ortsauflösung ist außerdem abgeschaltet (Fotos taggen › Durchlauf)." \
        if not E.GPS_ZU_ORT_AUFLOESEN else ""                          # Schritt 112: immer nennen, wenn aus
    if not mit_gps:
        return (text + ordner_text + " – ohne GPS in den Fotos kann kein Ort ermittelt werden (z. B. Kamera ohne GPS, "
                "Bilder aus Messengern)." + aus_text)
    if not E.GPS_ZU_ORT_AUFLOESEN:
        return text + ordner_text + " – die Ortsauflösung ist abgeschaltet (Fotos taggen › Durchlauf)."
    orte = sum(1 for z in mit_gps if z.get("Ermittelter_Ort") or z.get("Ermitteltes_Land"))
    text += f", davon {n(orte)} mit ermitteltem Ort" + ordner_text
    if geo_abgeschaltet:
        text += " – die Ortsauflösung wurde nach Fehlern in Folge abgeschaltet (Internetverbindung prüfen)"
    return text + "."
