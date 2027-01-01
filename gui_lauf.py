"""Fotiqueta: Hauptfenster - Lauf: Start/Stopp, KI-Prüfung, Fortschritt, Zusammenfassung, Laufende, Ausgabe.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 275 ein eigenes Modul (vorher in gui_haupt.py). Namen anderer Module
werden als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen. Die Texte stehen weiter in sprachen\\<kürzel>\\haupt.json.
"""
import os
import sys
import time
import queue
import threading
import traceback
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_sprache                      # Texte des Hauptfensters (sprachen\<kürzel>\haupt.json)
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung (statt Text auswerten)
import ft_uebersicht                   # Schritt 332: Lauf über Nacht beim nächsten Start melden
import ft_sicherung                    # Schritt 393: Platz für die Sicherung
import ft_problemfotos                 # Schritt 429: noch offene Problemfotos in der Meldung am Laufende
import ft_inhalt                       # Schritt 239: Felder je Sprache der Tags
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_texte
import gui_stil


def _hl_text(*pfad, **werte):
    """Schritt 275 (Regel 8): Texte des Hauptfensters (sprachen\\<sprache>\\haupt.json), eigener Name je Modul."""
    return ft_sprache.text("haupt", *pfad, **werte)


# ----------------------------------------------------------------------------------------------------------------
# Lauf im Hintergrund
# ----------------------------------------------------------------------------------------------------------------
class QueueSchreiber:
    """Leitet print-Ausgaben zeilenweise in eine Queue (Anzeige im Fenster)."""
    def __init__(self, q):
        self.q, self.puffer = q, ""

    def write(self, text):
        self.puffer += str(text)
        while "\n" in self.puffer:
            zeile, self.puffer = self.puffer.split("\n", 1)
            self.q.put(("zeile", zeile, None))
        return len(str(text))

    def flush(self):
        if self.puffer:
            self.q.put(("zeile", self.puffer, None))
            self.puffer = ""

    def mit_kennung(self, text, kennung):
        """Schritt 211: Zeile mit Kennung (ft_ausgabe.HOERER) - in derselben Queue wie print, also in der richtigen
        Reihenfolge. Die Kennung hängt an der ersten nicht leeren Zeile, Folgezeilen bekommen nur die Farbe."""
        self.flush()
        zeilen = str(text).split("\n")
        erste = next((i for i, z in enumerate(zeilen) if z.strip()), 0)
        nur_stufe = {"stufe": kennung["stufe"]} if kennung.get("stufe") else None
        for i, z in enumerate(zeilen):
            self.q.put(("zeile", z, kennung if i == erste else (nur_stufe if z.strip() else None)))


class Lauf:
    def __init__(self):
        self.q = queue.Queue()
        self.thread = None
        self.stopp_gewuenscht = False
        self.reserviert = False         # Schritt 269: Start vorgemerkt (KI-Prüfung läuft) - zählt als „läuft“

    def laeuft(self):
        """Läuft eine Aufgabe - oder ist der Start vorgemerkt (Schritt 269: während der KI-Prüfung darf keine andere
        Aufgabe beginnen, sonst liefen danach zwei gleichzeitig auf denselben Fotos)."""
        return self.reserviert or (self.thread is not None and self.thread.is_alive())

    def starte(self, ziel=None):
        """ziel = auszuführende Funktion (Standard: Tagging-Lauf). Ausgaben landen immer im Fenster."""
        if self.thread is not None and self.thread.is_alive():      # Schritt 269: nie zwei Arbeiter zugleich
            raise RuntimeError("Lauf.starte: es läuft schon eine Aufgabe")
        self.reserviert = False
        self.stopp_gewuenscht = False
        # Schritt 513: ein Stopp aus der vorigen Aufgabe gilt nicht für diese - für ALLE Aufgaben (bisher setzte ihn nur ein
        # Teil zurück; beim Zurücknehmen nach einem gestoppten Lauf brach das Warten auf Fotiqueta Albums sofort ab)
        ft.ABBRUCH_ANGEFORDERT = False
        self.ziel = ziel or ft.main
        self.thread = threading.Thread(target=self._arbeite, daemon=True)
        self.thread.start()

    def stoppe(self):
        """Stopp nach dem aktuellen Bild. main() setzt das Signal beim Start zurück - deshalb wird es bei jedem
        Abholen der Ausgabe erneut gesetzt (siehe halte_stopp_aufrecht)."""
        self.stopp_gewuenscht = True
        ft.ABBRUCH_ANGEFORDERT = True

    def halte_stopp_aufrecht(self):
        if self.stopp_gewuenscht and self.laeuft():
            ft.ABBRUCH_ANGEFORDERT = True

    def _arbeite(self):
        alt_out, alt_err = sys.stdout, sys.stderr
        schreiber = QueueSchreiber(self.q)
        sys.stdout = sys.stderr = schreiber
        ft_ausgabe.HOERER = schreiber.mit_kennung               # Schritt 211: Zeilen mit Kennung
        try:
            getattr(self, "ziel", ft.main)()
        except FileNotFoundError as e:
            ft_ausgabe.zeile(_hl_text("abbruch", fehler=e), art="abbruch", stufe="fehler")
        except Exception:
            traceback.print_exc()
        finally:
            try:
                ft.rechtschreibung_freigeben()                     # Schritt 247: Prüfer dieses Threads freigeben
            except Exception:
                pass
            schreiber.flush()
            ft_ausgabe.HOERER = None
            sys.stdout, sys.stderr = alt_out, alt_err
            self.q.put(("ende", None))


class _KnopfZustand:
    """Stellvertreter für start_knopf / stopp_knopf: Die Lauf-Logik schaltet weiter beide (state="normal"/"disabled"),
    angezeigt wird EIN Knopf (Schritt 151, Nutzer 27.11.2026: Start/Stopp als ein Knopf – „passt gut“)."""

    def __init__(self, besitzer, name):
        self.besitzer, self.name, self.state = besitzer, name, "normal" if name == "start" else "disabled"

    def configure(self, **kw):
        if "state" in kw:
            self.state = str(kw["state"])
            self.besitzer.zeigen()

    config = configure

    def cget(self, schluessel):
        return self.state if schluessel == "state" else self.besitzer.knopf.cget(schluessel)

    def __getitem__(self, schluessel):
        return self.cget(schluessel)

    def instate(self, zustaende):
        gesperrt = self.state == "disabled"
        return all((z == "disabled") == gesperrt if not z.startswith("!") else (z[1:] == "disabled") != gesperrt
                   for z in zustaende)

    def invoke(self):
        if self.state != "disabled":
            return self.besitzer.app.starten() if self.name == "start" else self.besitzer.app.stoppen()


class StartStopp:
    """Start, Pause und Stoppen (Schritt 484, Nutzer 19.12.2026: „Start wird zu Pause, Pause wird zu Start und Stoppen
    ist immer rechts aktiv. und das überall“): links EIN großer Knopf „▶ Start“ (blau) → während des Laufs „❚❚ Pause“ →
    in der Pause „▶ Fortsetzen“ (blau); rechts daneben immer „■ Stoppen“ (rot, grau ohne Lauf; nach dem Klick grau
    „Wird gestoppt …“, bis das aktuelle Foto fertig ist). Der linke Knopf ist etwa 1 s nach dem Start gesperrt (ein
    Doppelklick pausiert nicht gleich wieder). Vorher (Schritt 151) war Start/Stopp ein einziger Knopf."""
    SPERRE_MS = 1000

    def __init__(self, app, eltern):
        self.app = app
        self.knopf = gui_stil.Knopf(eltern, _hl_text("start"), self._klick, art="primaer", gross=True,
                                    hinweis=_hl_text("start_hinweis"))
        self.stopp_anzeige = gui_stil.Knopf(eltern, _hl_text("stoppen"), self._stopp_klick, art="stopp", gross=True,
                                            hinweis=_hl_text("stoppen_hinweis"))
        self.knopf.configure(highlightthickness=1, highlightbackground=gui_stil.KARTE)   # Schritt 485: Platz für den
        self.knopf.rand = gui_stil.KARTE                                               # Rand von „❚❚ Pause“
        self.start, self.stopp = _KnopfZustand(self, "start"), _KnopfZustand(self, "stopp")
        self._gesperrt_bis = 0.0
        self._stopp_vorher = False
        # gleich breit in allen drei Zuständen - sonst rückt „■ Stoppen“ beim Wechsel Start/Pause/Fortsetzen hin und her
        # (Schritt 491: auf den Punkt genau über gui_stil.knopf_fest)
        self._texte = [_hl_text(t) for t in ("start", "pause", "fortsetzen")]
        self.zeigen()

    def _text_bild(self, text, pause_farbe):
        """Schritt 490: „Pause“ mit gezeichnetem Symbol (pause_farbe), sonst nur Text (▶ steht im Text).
        Schritt 491: immer gleich breit (gui_stil.knopf_fest)."""
        bild = gui_stil.pause_symbol(pause_farbe, gui_stil.px(13)) if pause_farbe else None
        gui_stil.knopf_fest(self.knopf, text, self._texte, bild, gui_stil.px(13))

    def packen(self, **kw):
        """Beide Knöpfe nebeneinander (links Start/Pause, rechts Stoppen)."""
        self.knopf.pack(side="left", **kw)
        self.stopp_anzeige.pack(side="left", padx=(gui_stil.px(8), 0))

    def _klick(self):
        if self.stopp.state != "disabled":                 # Lauf läuft: Pause bzw. Fortsetzen
            if time.time() < self._gesperrt_bis or not getattr(self.app, "aufgabe_pausierbar", False):
                return                                     # Schritt 492: Aufgabe ohne Pause (Schreiben …)
            self.app.pause_umschalten()
        elif self.start.state != "disabled":
            self.start.invoke()

    def _stopp_klick(self):
        if self.stopp.state != "disabled":
            self.stopp.invoke()

    def zeigen(self):
        k, s = self.knopf, self.stopp_anzeige
        stopp_an = self.stopp.state != "disabled"
        if stopp_an and not self._stopp_vorher:            # gerade gestartet: kurz sperren
            self._gesperrt_bis = time.time() + self.SPERRE_MS / 1000
            try:
                k.after(self.SPERRE_MS + 20, self.zeigen)
            except tk.TclError:
                pass
        self._stopp_vorher = stopp_an
        laeuft = hasattr(self.app, "lauf") and self.app.lauf.laeuft()
        gestoppt = laeuft and getattr(self.app.lauf, "stopp_gewuenscht", False)
        if stopp_an and not getattr(self.app, "aufgabe_pausierbar", False):
            # Schritt 492 (Code-Prüfung): Aufgaben ohne Pause (Schreiben aus dem Tag-Editor, Gesichter schreiben …) -
            # „Pause“ grau; vorher meldete ein Klick „Pausiert“, obwohl die Aufgabe weiterlief
            self._text_bild(_hl_text("pause"), gui_stil.HELLGRAU)
            k.farbe("sekundaer")
            k.sperren(True)
        elif stopp_an:
            pausiert = bool(getattr(ft, "LAUF_PAUSE", False))
            self._text_bild(_hl_text("fortsetzen") if pausiert else _hl_text("pause"),
                            None if pausiert else gui_stil.GELB_SCHRIFT)
            k.farbe("primaer" if pausiert else "pause")           # Schritt 485/490: Pause in Infogelb
            k.sperren(time.time() < self._gesperrt_bis)
        elif self.start.state != "disabled":
            self._text_bild(_hl_text("start"), None)
            k.farbe("primaer")
            k.sperren(False)
        else:
            self._text_bild(_hl_text("pause") if gestoppt else _hl_text("start"), gui_stil.HELLGRAU if gestoppt else None)
            k.farbe("sekundaer")                           # gesperrt: grau statt blau
            k.sperren(True)
        s.configure(text=_hl_text("wird_gestoppt") if gestoppt and not stopp_an else _hl_text("stoppen"))
        s.sperren(not stopp_an)


class LaufSteuerung:
    """Lauf: Starten/Stoppen, KI-Prüfung, Fortschritt, Zusammenfassung, Laufende, Ausgabe je Seite.

    Teil des Hauptfensters: App erbt davon (Schritt 275 aus gui_haupt.py ausgelagert)."""

    # ---------- Lauf ----------
    def starten(self, nur_dateien=None):
        """Tagging-Lauf starten. nur_dateien (Schritt 69, „Neu taggen“ im Fenster Problemfotos): nur diese Fotos,
        immer als normaler, schreibender Lauf; Überspringen-Schalter und Probelauf gelten dafür nicht."""
        if self.lauf.laeuft():
            if nur_dateien:
                messagebox.showwarning(gui_einstellungen.TITEL, _hl_text("lauf", "laeuft_schon"))
            return
        if getattr(self, "_ki_pruefung_laeuft", False):     # Schritt 260: Prüfung des KI-Servers läuft noch
            return
        nf = getattr(self, "nacharbeiten_fenster", None)    # Schritt 492: „Nacharbeiten“ löscht gerade Duplikate
        if nf is not None and nf.papierkorb_laeuft_melden():
            return
        if self.ki_aus() and (nur_dateien or not self.vars["NUR_ANALYSIEREN"].get()):     # Schritt 176
            messagebox.showwarning(gui_einstellungen.TITEL, _hl_text("lauf", "ki_aus"))
            return
        werte = self.werte()
        fehler = gui_einstellungen.uebernehme_einstellungen(werte)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _hl_text("lauf", "korrigieren") + "\n\n- " + "\n- ".join(fehler))
            return
        gui_einstellungen.speichere_einstellungen(werte, self.einstellungs_pfad)
        ft.NUR_DATEIEN = list(nur_dateien) if nur_dateien else None
        if nur_dateien:                                    # gilt nur für diesen Lauf, nicht gespeichert
            ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False
        pfad, info = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(gui_einstellungen.TITEL, _hl_text("lauf", "exiftool", info=info))
            ft.NUR_DATEIEN = None
            return
        # Umbau-Schritt 4 (Nutzer 27.11.2026: „und das machen wir!“): „ALLE vorhandenen Tags ersetzen“ entfernt auch
        # eigene Tags - nur mit Sicherungsordner (ganzer Lauf rückgängig), nicht mit „*_original“ neben dem Foto
        if ft.schreibt_dateien() and ft.ALLE_TAGS_ERSETZEN and not ft.SICHERUNG_ORDNER:
            if messagebox.askyesno(gui_einstellungen.TITEL, _hl_text("lauf", "alle_tags"), icon="warning"):
                self.zeige_seite("sicherungen")
            ft.NUR_DATEIEN = None
            return
        platz = None
        # Schritt 260 (Nutzer 05.12.2026): KI-Server kurz prüfen, BEVOR der Lauf beginnt - sonst kam „nicht erreichbar“
        # erst nach der Bestandsaufnahme (große Ordner: Minuten). Gilt für jeden Lauf mit KI, auch Vergleichsmodus.
        if not ft.NUR_ANALYSIEREN:
            self._ki_pruefung_laeuft = True
            self.lauf.reserviert = True           # Schritt 269: andere Aufgaben sehen „läuft“ und starten nicht
            try:
                bereit = self._ki_bereit_pruefen()
                platz = self._sicherungsplatz_schaetzen(nur_dateien) if bereit else None      # Schritt 393
            finally:
                self._ki_pruefung_laeuft = False
                self.lauf.reserviert = False
            # externe Prüfung 15.12.2026: während der KI-Prüfung „Schließen“ gewählt - nicht mehr starten, sondern jetzt
            # schließen (vorher blieb schliessen_nach_ende stehen und beendete das Programm nach der nächsten Aufgabe)
            if getattr(self, "schliessen_nach_ende", False) and not self.lauf.laeuft():
                ft.NUR_DATEIEN = None
                self.schliessen_nach_ende = False
                self.root.after(50, self.beim_schliessen)
                return
            if not bereit or self.lauf.laeuft():
                ft.NUR_DATEIEN = None
                return
        if ft.schreibt_dateien():
            # Schritt 284 (Nutzer 07.12.2026: „zuviel an Informationen … eine einfache Liste mit kleinen Haken“): Ordner
            # gekürzt, Optionen als Liste ✓/–, ohne Modell, Sicherungsordner und Erklärungen in Klammern
            sicherung, ohne = gui_texte.sicherungs_hinweis_start(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
            kopf, rest = sicherung.split("\n", 1)        # erste Zeile = farbige Überschrift (rot AUS / grün AN)
            # Schritt 99: neuer Ordner mit unsauberen Dateinamen -> Tipp „Ordner bereinigen“ + eigener Knopf
            unsauber = 0 if nur_dateien else gui_texte.bereinigen_vorschlag(ft.BILD_ORDNER)
            abschnitte = gui_texte.start_abschnitte(
                rest, ft.BILD_ORDNER, dict(ft_inhalt.namen()).get(ft_inhalt.sprache(), ft_inhalt.sprache()),
                umfang=_hl_text("lauf", "neu_taggen", anzahl=len(nur_dateien)) if nur_dateien else None,
                probelauf=(_hl_text("lauf", "probelauf", anzahl=ft.PROBELAUF_ANZAHL)
                           if ft.PROBELAUF_ANZAHL and not nur_dateien else None),
                herunterfahren=bool(self.herunterfahren.get()),
                tipp=_hl_text("lauf", "tipp", anzahl=unsauber) if unsauber else "")
            text = gui_texte.start_text(abschnitte)
            # Nutzer 27.11.2026: „Nie ohne Sicherung“ - kein Knopf „Auf eigene Gefahr ohne Sicherung starten“ mehr
            knoepfe = [(_hl_text("lauf", "starten"), True)]
            if unsauber:
                knoepfe.append((_hl_text("lauf", "zuerst_bereinigen"), "bereinigen"))
            knoepfe.append((ft_sprache.text("allgemein", "abbrechen"), False))
            if platz and not platz["reicht"]:
                # Schritt 393: zuerst diese eine Entscheidung - danach kommt die gewohnte Start-Rückfrage
                kopf_p = _hl_text("platz", "kopf")
                teile = [("ansehen", _hl_text("platz", "bedarf" if platz["ganz"] else "bedarf_mindestens",
                                              braucht=ft_sicherung.platz_text(platz["braucht"]),
                                              frei=ft_sicherung.platz_text(platz["frei"]))),
                         ("info", _hl_text("platz", "stoppt")), ("klein", _hl_text("platz", "wechsel"))]
                wahl = gui_dialoge.waehle_knopf(
                    self.root, gui_dialoge.abschnitte_text(kopf_p, teile),
                    [(_hl_text("platz", "anderer"), "anderer"), (_hl_text("platz", "weiter"), "weiter"),
                     (ft_sprache.text("allgemein", "abbrechen"), None)],
                    kopf=kopf_p, kopf_farbe=gui_stil.TEXT, symbol="ampel_gelb", fokus=0, abschnitte=teile, primaer=0)
                if wahl == "anderer":
                    neu = filedialog.askdirectory(parent=self.root, title=_hl_text("platz", "waehlen"))
                    if neu:
                        self.vars["SICHERUNG_ORDNER"].set(os.path.normpath(neu))
                        ft.NUR_DATEIEN = None
                        # neu beginnen: prüft den Ordner und den Platz dort noch einmal
                        self.root.after(50, lambda: self.starten(nur_dateien))
                        return
                if wahl != "weiter":
                    ft.NUR_DATEIEN = None
                    return
            antwort = gui_dialoge.waehle_knopf(self.root, text, knoepfe, kopf=kopf,
                                               kopf_farbe=gui_system.WARN_ROT if ohne else gui_system.OK_GRUEN,
                                               symbol="warning" if ohne else "question", fokus=0, abschnitte=abschnitte,
                                               primaer=0)
            if antwort == "bereinigen":
                self.zeige_reiter("Ordner bereinigen")
            if antwort is not True:
                ft.NUR_DATEIEN = None
                return
        self.lauf_info, self.lauf_modus = {}, ("analyse" if ft.NUR_ANALYSIEREN else
                                               "vergleich" if ft.NUR_VERGLEICHEN else "normal")
        self.lauf_sicherung_an = bool(ft.SICHERUNG_ERSTELLEN)
        self.lauf_herunterfahren = bool(self.herunterfahren.get())
        self.aufgabe_art = "lauf"
        self.aufgabe_pausierbar = True                             # Schritt 489: der KI-Lauf kennt die Pause
        ft.LAUF_PAUSE = False                                      # Schritt 484
        self.status_ordner = self.vars["BILD_ORDNER"].get().strip()    # Schritt 288: Zahlen gehören diesem Ordner
        self._ausgabe_fuer("lauf")                                 # Schritt 86
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.balken.stop()
        self.balken.configure(mode="determinate", value=0, maximum=1)
        self.balken.grid()                                     # Schritt 159: erst ab dem ersten Lauf sichtbar
        self.start_zeit, self.erstes_bild_zeit = time.time(), None
        self.bearbeitet, self.erster_treffer_zeit = 0, None
        self.such_phase = None                                 # Schritt 426
        self.fortschritt_text.configure(text=_hl_text("lauf", "laeuft"))
        for schl in ("rest", "je", "noch"):
            if schl in self.status_werte:
                self.status_werte[schl].configure(text="–")
        if hasattr(self, "kpi_hervorheben"):                   # Schritt 416
            self.kpi_hervorheben(True)
        self.start_knopf.configure(state="disabled")
        self.stopp_knopf.configure(state="normal")
        self.setze_dateinamen_knoepfe("disabled")
        self.nach_ende = None
        if self.einstellungen_sichtbar():                 # Schritt 58: Ausgabe bekommt die ganze Höhe
            self.automatisch_eingeklappt = True
            self.einstellungen_umschalten(False)
        self.lauf.starte()
        self._arbeit_in_seitenleiste("lauf")

    PLATZ_PRUEFUNG_HOECHSTENS = 20  # Schritt 393: Sekunden - große NAS-Ordner; danach zählt, was bis dahin gefunden ist

    def _sicherungsplatz_schaetzen(self, nur_dateien=None):
        """Schritt 393: Platzbedarf der Sicherung im Hintergrund schätzen (ft_sicherung.platz_schaetzung), das Fenster
        bleibt bedienbar. None, wenn der Lauf nichts in einen Sicherungsordner sichert oder es nicht feststellbar ist."""
        if not (ft.schreibt_dateien() and ft.SICHERUNG_ERSTELLEN and ft.SICHERUNG_ORDNER):
            return None
        ergebnis, ende = {}, time.time() + self.PLATZ_PRUEFUNG_HOECHSTENS

        def arbeit():
            try:
                ergebnis["r"] = ft_sicherung.platz_schaetzung(
                    ft.BILD_ORDNER, ft.SICHERUNG_ORDNER, dateien=nur_dateien,
                    hoechstens=0 if nur_dateien else ft.PROBELAUF_ANZAHL, abbruch=lambda: time.time() > ende)
            except Exception:                                # nie den Start verhindern - der Lauf prüft selbst weiter
                pass
        alter_text = self.fortschritt_text.cget("text")
        t = threading.Thread(target=arbeit, daemon=True)
        t.start()
        t.join(0.3)                                          # meist sofort fertig - dann flackert nichts
        try:
            if t.is_alive():
                self.fortschritt_text.configure(text=_hl_text("platz", "pruefen"))
                self.start_knopf.configure(state="disabled")
                while t.is_alive() and time.time() < ende + 2:
                    self.root.update()
                    t.join(0.03)
                self.start_knopf.configure(state="normal")
                self.fortschritt_text.configure(text=alter_text)
        except tk.TclError:                                  # Fenster inzwischen geschlossen
            return None
        return ergebnis.get("r")

    KI_PRUEFUNG_HOECHSTENS = 12     # Schritt 269: Sekunden - danach gilt der Server als „nicht erreichbar“

    def _ki_bereit_pruefen(self):
        """Schritt 260: True = KI-Server antwortet und das Modell ist da. Sonst Hinweis „KI-Modell nicht erreichbar“
        mit „Erneut prüfen“ / „Lauf abbrechen“ (Abbrechen ist vorgewählt, Esc/Kreuz = abbrechen). Die Prüfung läuft im
        Hintergrund (Server hängt: höchstens KI_PRUEFUNG_HOECHSTENS Sekunden), das Fenster bleibt bedienbar; Start und
        alle anderen Aufgaben sind so lange gesperrt (Lauf.reserviert, Schritt 269)."""
        while True:
            ergebnis = {}
            server = ft.ki_server_name()

            def arbeit():
                try:
                    ergebnis["r"] = ft.ki_bereit()
                except Exception as e:                       # nie hängen bleiben - als „nicht erreichbar“ werten
                    ergebnis["r"] = ("nicht_erreichbar", str(e))
            alter_text = self.fortschritt_text.cget("text")
            self.fortschritt_text.configure(text=_hl_text("lauf", "ki_pruefen", server=server))
            self.start_knopf.configure(state="disabled")
            self.root.configure(cursor="watch")
            t = threading.Thread(target=arbeit, daemon=True)
            t.start()
            ende = time.time() + getattr(self, "KI_PRUEFUNG_HOECHSTENS", LaufSteuerung.KI_PRUEFUNG_HOECHSTENS)
            try:
                while t.is_alive():
                    if time.time() > ende:                   # Schritt 269: Ollama mit vielen Modellen o. Ä.
                        ergebnis["r"] = ("nicht_erreichbar", ft.verbindungsfehler_text(TimeoutError()))
                        break
                    self.root.update()
                    t.join(0.03)
            except tk.TclError:                              # Fenster während der Prüfung geschlossen
                return False
            finally:
                try:
                    self.root.configure(cursor="")
                    self.start_knopf.configure(state="normal")
                    self.fortschritt_text.configure(text=alter_text)
                except tk.TclError:
                    pass
            r = ergebnis.get("r")
            if r is None:
                self.modell_nach_pruefung()
                return True
            art, fehler = r
            fehler = str(fehler).strip()
            if len(fehler) > 300:
                fehler = fehler[:300] + " …"
            if art == "modell":
                kopf, text = _hl_text("lauf", "ki_modell_kopf"), _hl_text("lauf", "ki_modell", fehler=fehler)
            else:
                kopf = _hl_text("lauf", "ki_nicht_erreichbar_kopf")
                text = _hl_text("lauf", "ki_nicht_erreichbar", server=server, adresse=ft.LM_STUDIO_URL,
                                hilfe=ft.ki_server_hilfe(), fehler=fehler)
            antwort = gui_dialoge.waehle_knopf(
                self.root, text, [(_hl_text("lauf", "erneut_pruefen"), "nochmal"), (_hl_text("lauf", "abbrechen"), False)],
                kopf=kopf, kopf_farbe=gui_system.WARN_ROT, symbol="warning", fokus=1)
            if antwort != "nochmal":
                return False

    def stoppen(self):
        self.lauf.stoppe()
        ft.LAUF_PAUSE = False                                   # Schritt 484: aus der Pause heraus stoppen
        # Schritt 492 (Code-Prüfung): Anzeige der Pause sofort zurück (Knöpfe, Seitenleiste, Statuszeile) - vorher blieb
        # bis zum Ende der Aufgabe „▶ Fortsetzen“ stehen und der Eintrag in der Seitenleiste gelb
        LaufSteuerung._pause_knoepfe_zeigen(self)
        self.stopp_knopf.configure(state="disabled")
        self._gesichter_stopp("disabled")
        self._tiere_stopp("disabled")
        self.fortschritt_text.configure(text=_hl_text("lauf", "stoppt"))

    # ---------- Schritt 484: ❚❚ Pause / ▶ Fortsetzen (KI-Lauf und „Ordner prüfen“)
    def pause_umschalten(self):
        if getattr(ft, "LAUF_PAUSE", False):
            self.lauf_fortsetzen()
        else:
            self.lauf_pausieren()

    def lauf_pausieren(self):
        """Der Lauf hält vor dem nächsten Bild bzw. der nächsten Datei an (das aktuelle wird fertig) - die Grafikkarte und
        die Platte haben dann Ruhe (Nutzer 19.12.2026: „Akkuleistung sparen“, „Dateisystem freigeben“)."""
        if not self.lauf.laeuft() or getattr(ft, "LAUF_PAUSE", False) or self.lauf.stopp_gewuenscht:
            return
        if not getattr(self, "aufgabe_pausierbar", False):      # Schritt 492: diese Aufgabe kennt keine Pause
            return
        ft.LAUF_PAUSE = True
        self._pause_seit = time.time()
        self._text_vor_pause = self.fortschritt_text.cget("text")
        self.fortschritt_text.configure(text=_hl_text("pausiert", stand=self._text_vor_pause))
        self._pause_knoepfe_zeigen()

    def lauf_fortsetzen(self):
        """Dort weiter, wo angehalten wurde - die Pause zählt nicht zur Zeit je Bild und zur Restzeit."""
        if not getattr(ft, "LAUF_PAUSE", False):
            return
        dauer = time.time() - getattr(self, "_pause_seit", time.time())
        for name in ("start_zeit", "erstes_bild_zeit", "erster_treffer_zeit"):
            if getattr(self, name, None) is not None:
                setattr(self, name, getattr(self, name) + dauer)
        ft.LAUF_PAUSE = False
        vorher = getattr(self, "_text_vor_pause", "")
        if self.fortschritt_text.cget("text") == _hl_text("pausiert", stand=vorher):
            self.fortschritt_text.configure(text=vorher)
        self._pause_knoepfe_zeigen()

    def pause_knopf_bauen(self, eltern):
        """Schritt 486: „❚❚ Pause“ / „▶ Fortsetzen“ als ttk-Knopf neben einem „■ Stoppen“ (Gesichter, Haustiere,
        Duplikate suchen) - links vom Stopp-Knopf (Nutzer: „Stoppen ist immer rechts“)."""
        breite = max(len(_hl_text(t)) for t in ("pause", "fortsetzen")) + 1
        k = ttk.Button(eltern, text=_hl_text("pause"), style="Pause.TButton", command=self.pause_umschalten, width=breite,
                       image=gui_stil.pause_symbol(), compound="left")        # Schritt 490: gezeichnetes Symbol
        gui_dialoge.Hinweis(k, _hl_text("pause_hinweis"))
        LaufSteuerung._fortsetzen_stil_angleichen(k)
        if not hasattr(self, "_pause_ttk_knoepfe"):
            self._pause_ttk_knoepfe = []
        self._pause_ttk_knoepfe.append(k)
        return k

    @staticmethod
    def _fortsetzen_stil_angleichen(k):
        """Schritt 491 (Nutzer: Stoppen soll nicht hüpfen): „▶ Fortsetzen“ hat kein Pause-Symbol - der Stil
        „Fortsetzen.TButton“ (blau wie Start) bekommt links und rechts so viel mehr Rand, wie das Symbol breit ist."""
        st = ttk.Style()
        if getattr(LaufSteuerung, "_fortsetzen_stil_fertig", False):
            return
        try:
            k.update_idletasks()
            mit = k.winfo_reqwidth()
            k.configure(image="", style="Start.TButton")
            ohne = k.winfo_reqwidth()
            k.configure(image=gui_stil.pause_symbol(), style="Pause.TButton")
            st.layout("Fortsetzen.TButton", st.layout("Start.TButton"))
            for opt in ("font", "background", "foreground", "relief", "borderwidth", "anchor"):
                wert = st.lookup("Start.TButton", opt)
                if wert != "":
                    st.configure("Fortsetzen.TButton", **{opt: wert})
            st.map("Fortsetzen.TButton", **{o: st.map("Start.TButton", o) for o in ("background", "foreground", "relief")})
            roh = st.lookup("Start.TButton", "padding") or (18, 5)
            pad = [int(float(x)) for x in (roh if isinstance(roh, (tuple, list)) else str(roh).split())] or [18, 5]
            lr, ob = pad[0], pad[1] if len(pad) > 1 else pad[0]
            mehr = max(0, mit - ohne)
            st.configure("Fortsetzen.TButton", padding=(lr + mehr // 2, ob, lr + mehr - mehr // 2, ob),
                         font=st.lookup("Start.TButton", "font") or ("Segoe UI", 10, "bold"))
            LaufSteuerung._fortsetzen_stil_fertig = True
        except (tk.TclError, ValueError):
            pass

    def _pause_knoepfe_zeigen(self):
        ss = getattr(self, "start_stopp", None)
        if ss is not None:
            ss.zeigen()
        pausiert = bool(getattr(ft, "LAUF_PAUSE", False))
        LaufSteuerung._status_farbe_zeigen(self, pausiert)
        if getattr(self, "nav_arbeit", None) and hasattr(self, "setze_nav_zahl"):     # Schritt 489: „⏸“ in der Leiste
            self.setze_nav_zahl(self.nav_arbeit, *self.nav_stand.get(self.nav_arbeit, (0, False, "")))
        if hasattr(self, "status_knoepfe_zeigen"):
            self.status_knoepfe_zeigen()
        for k in getattr(self, "_pause_ttk_knoepfe", []):
            try:
                k.configure(text=_hl_text("fortsetzen" if pausiert else "pause"),
                            style="Fortsetzen.TButton" if pausiert else "Pause.TButton",   # Schritt 491: gleich breit
                            image="" if pausiert else gui_stil.pause_symbol(), compound="left")   # Schritt 490
            except tk.TclError:
                pass
        if (getattr(self, "pruefung_ergebnis", None) or {}).get("laeuft") and hasattr(self, "_pruefung_start_zeigen"):
            self._pruefung_start_zeigen("start", "primaer", laeuft=True)

    def _status_farbe_zeigen(self, pausiert):
        """Schritt 490 (Nutzer 19.12.2026: „Ich gehe zurück auf Pause, ist gelb … Gelb aber in unserem Infogelb“): in der
        Pause steht „Pausiert · …“ als gelbes Schild (wie „!“ in der Seitenleiste), sonst grau auf der Karte."""
        try:
            if pausiert:
                self.fortschritt_text.configure(fg=gui_stil.GELB_SCHRIFT, bg=gui_stil.GELB_HELL, padx=gui_stil.px(6))
            else:
                self.fortschritt_text.configure(fg=gui_stil.GRAU, bg=gui_stil.KARTE, padx=0)
        except (AttributeError, tk.TclError):
            pass

    def lese_queue(self):
        self.lauf.halte_stopp_aufrecht()
        # Schritt 254 (Code-Prüfung): Meldung zum Umzug der Bibliotheken, die beim Aufbau des Fensters ohne Hörer kam
        offen = getattr(ft, "UMZUG_MELDUNGEN", None)
        while isinstance(offen, list) and offen:
            self.lauf.q.put(("zeile", offen.pop(0), {"stufe": "info"}))
        try:
            for _ in range(500):
                eintrag = self.lauf.q.get_nowait()
                art, inhalt = eintrag[0], eintrag[1]
                kennung = eintrag[2] if len(eintrag) > 2 else None      # Schritt 211 (ft_ausgabe)
                if art == "zeile":
                    self.schreibe(inhalt, kennung)
                    self.aktualisiere_fortschritt(inhalt, kennung)
                    self.aktualisiere_statuszeile(inhalt, kennung)
                    self.merke_laufzeile(inhalt, kennung)
                else:
                    # Schritt 163: „ende“ kommt kurz VOR dem Ende des Threads - erst abwarten, sonst gilt der Lauf in
                    # lauf_beendet noch als laufend (Zahl-Schild „Gesichter“ würde nicht aufgefrischt)
                    t = getattr(self.lauf, "thread", None)
                    if isinstance(t, threading.Thread) and t is not threading.current_thread():
                        t.join(timeout=2)
                    self.lauf_beendet()
        except queue.Empty:
            pass
        self.root.after(100, self.lese_queue)

    def aktualisiere_fortschritt(self, zeile, kennung=None):
        """Fortschrittszeile und Balken. Seit Schritt 211 aus der Kennung der Zeile (ft_ausgabe), nicht aus dem Text."""
        kennung = kennung if isinstance(kennung, dict) else {}
        art = kennung.get("art")
        if art in ("ergebnis", "vorgang_ergebnis", "plan"):
            self.ergebnis_text = zeile.strip()          # Tagging-Lauf und „Ordner bereinigen“ / „Sicherungen“
        # Schritt 115: Gesichter lernen/suchen (auch nach dem Taggen) in die Fortschrittszeile - sie zeigt immer,
        # was das Programm JETZT macht (vorher blieb „Bild 234 von 234“ stehen)
        # Schritt 193 (Code-Prüfung): ebenso „Tiere suchen/lernen“ (auch die Tiersuche nach dem Taggen)
        if art == "aufgabe" and not self.lauf.stopp_gewuenscht:
            if getattr(ft, "LAUF_PAUSE", False):               # Schritt 493 (Code-Prüfung): eine nachlaufende Zeile
                self._text_vor_pause = zeile.strip()           # ersetzte in der Pause „Pausiert · …“
                self.fortschritt_text.configure(text=_hl_text("pausiert", stand=zeile.strip()))
            else:
                self.fortschritt_text.configure(text=zeile.strip())
            # Schritt 181: „… 2.400/17.788 Fotos“ - der Balken zeigt den echten Stand statt nur Bewegung
            nr, gesamt = kennung.get("nr"), kennung.get("gesamt")
            # Schritt 426 (Nutzer 17.12.2026: Balken am Ende „unruhig“): die Suchen nach dem Lauf füllen den Balken EINMAL
            # gemeinsam von links nach rechts (Gesichter bis zur Hälfte, dann Tiere) - nie zurück, auch nicht beim Einlesen
            if kennung.get("phase"):
                self.such_phase = (kennung.get("was"), *kennung["phase"])
                if str(self.balken.cget("mode")) == "indeterminate":       # Schritt 430: Aufgabe mit Phasen
                    self.balken.stop()
                self.balken.configure(mode="determinate", maximum=1.0, value=self.such_phase[1] / self.such_phase[2])
            phase = getattr(self, "such_phase", None)
            if phase and phase[0] == kennung.get("was"):
                if isinstance(nr, int) and isinstance(gesamt, int) and not kennung.get("teil"):
                    self.balken.configure(maximum=1.0, value=(phase[1] + min(nr / max(gesamt, 1), 1)) / phase[2])
            elif isinstance(nr, int) and isinstance(gesamt, int):
                if str(self.balken.cget("mode")) == "indeterminate":
                    self.balken.stop()
                self.balken.configure(mode="determinate", maximum=max(gesamt, 1), value=min(nr, gesamt))
                if not self.balken.winfo_manager():
                    self.balken.grid()
        f = gui_texte.lese_fortschritt(kennung)
        if not f:
            return
        nr, gesamt = f
        # Schritt 195 (Nutzer 28.11.2026: Balken beim „In Fotos schreiben“ „läuft nur hin und her“): Aufgaben
        # (Namen schreiben …) starten den Balken unbestimmt - kommt eine Zeile „[3/64] …“, zeigt er ab dann den
        # echten Stand. Der Probelauf gilt nur für Tagging-Läufe, nicht für Aufgaben.
        aufgabe = getattr(self, "aufgabe_art", "") == "aufgabe"
        if aufgabe and nr is not None and str(self.balken.cget("mode")) == "indeterminate":
            self.balken.stop()
            self.balken.configure(mode="determinate")
        ziel = min(ft.PROBELAUF_ANZAHL, gesamt) if ft.PROBELAUF_ANZAHL and not aufgabe else 0
        self.balken.configure(maximum=max(ziel or gesamt, 1))
        if nr is None:
            return
        jetzt = time.time()
        if ziel:
            # Probelauf: Es zählen nur geänderte bzw. im Vergleichsmodus analysierte Bilder - genau wie beim Stopp
            # im Skript. Übersprungene Bilder gehen schnell und verfälschen sonst die Restzeit.
            if kennung.get("bearbeitet"):
                self.bearbeitet = getattr(self, "bearbeitet", 0) + 1
                if getattr(self, "erster_treffer_zeit", None) is None:
                    self.erster_treffer_zeit = jetzt
            fertig = min(getattr(self, "bearbeitet", 0), ziel)
            self.balken.configure(value=fertig)
            z = ft_zahlen.zahl
            text = _hl_text("fortschritt", "probelauf", fertig=z(fertig), ziel=z(ziel), nr=z(nr), gesamt=z(gesamt))
            LaufSteuerung._kpi_noch(self, ziel - fertig)
            # Schritt 363: Restzeit und „je Bild“ nur noch in den Kacheln (vorher auch in dieser Zeile)
            if fertig > 1:
                pro_bild = (jetzt - self.erster_treffer_zeit) / (fertig - 1)
                LaufSteuerung._kpi_zeit(self, pro_bild, ziel - fertig)     # über App: Tests rufen mit einer Attrappe auf
        else:
            self.balken.configure(value=nr)
            if self.erstes_bild_zeit is None:
                self.erstes_bild_zeit = jetzt
            if aufgabe:
                LaufSteuerung._kpi_aufgabe(self, gesamt)
            text = _hl_text("fortschritt", "foto" if aufgabe else "bild", nr=ft_zahlen.zahl(nr),
                            gesamt=ft_zahlen.zahl(gesamt))
            vergangen = jetzt - self.erstes_bild_zeit
            if aufgabe and getattr(self, "aufgabe_restzeit", False) and 1 < nr < gesamt and vergangen >= 3:
                text += " · " + ft_zahlen.restzeit_text(self.aufgabe_uhr.schaetze(vergangen, nr - 1, gesamt - 1))
            LaufSteuerung._kpi_noch(self, gesamt - nr)
            if nr > 1:                         # Schritt 363: Restzeit und „je Bild“ nur noch in den Kacheln
                pro_bild = (jetzt - self.erstes_bild_zeit) / (nr - 1)
                LaufSteuerung._kpi_zeit(self, pro_bild, gesamt - nr)
        if getattr(ft, "LAUF_PAUSE", False):                   # Schritt 484: in der Pause bleibt „❚❚ Pausiert“ stehen
            self._text_vor_pause = text
            text = _hl_text("pausiert", stand=text)
        if not self.lauf.stopp_gewuenscht:
            self.fortschritt_text.configure(text=text)

    def _kpi_aufgabe(self, gesamt):
        """Schritt 444 (Nutzer 17.12.2026, beim Schreiben der Alben: „‚Bilder Gesamt‘ werden aber nicht angezeigt … Die Leiste
        ist aber nicht im Design wie beim ‚taggen‘“): auch beim Schreiben ohne KI die laufenden Werte hervorheben und die
        Anzahl der Fotos dieser Aufgabe zeigen. Danach steht dort wieder der Stand des letzten Laufs."""
        if not hasattr(self, "kpi_hervorheben") or getattr(self, "kpi_lauf_an", False):     # schon an
            return
        self.kpi_hervorheben(True)
        wert = self.status_werte.get("gesamt")
        if wert is not None:
            self._kpi_gesamt_vorher = wert.cget("text")
            wert.configure(text=ft_zahlen.zahl(gesamt))

    def _kpi_noch(self, rest_bilder):
        """Schritt 363: Kachel „Noch zu tun“ - zählt mit jedem Bild herunter."""
        werte = getattr(self, "status_werte", {})
        if "noch" in werte:
            werte["noch"].configure(text=ft_zahlen.zahl(max(0, rest_bilder)))
        if hasattr(self, "kpi_foto_fertig"):                   # Schritt 417
            self.kpi_foto_fertig()

    def _kpi_zeit(self, pro_bild, rest_bilder):
        """Schritt 151: Statuswerte „Restzeit“ und „je Bild“ (gleiche Rechnung wie die Fortschrittszeile)."""
        werte = getattr(self, "status_werte", {})
        if "je" in werte:
            werte["je"].configure(text=gui_texte.dauer_je_bild_text(pro_bild))
        if "rest" in werte:
            # Schritt 335 (Nutzer 13.12.2026, ÖNORM A 1080 / DIN 5008): „ungefähr“ vor einer Zeitangabe = Tilde mit geschütztem
            # Leerzeichen („~ 19 s“) statt „≈“ (Vergleichszeichen) - je Sprache: en „~19 s“, es „aprox. 19 s“
            werte["rest"].configure(text=_hl_text("fortschritt", "rest_kachel",
                                                  zeit=gui_texte.zeit_text(pro_bild * max(0, rest_bilder))))

    def merke_laufzeile(self, zeile, kennung=None):
        """Für die Zusammenfassung am Laufende: Ergebnis, „Bitte ansehen“, Sicherung, Abbruch, CSV - seit Schritt 211
        aus der Kennung der Zeile (ft_ausgabe), nicht mehr aus dem Text."""
        info = getattr(self, "lauf_info", None)
        if info is None or not isinstance(kennung, dict):
            return
        art, z = kennung.get("art"), zeile.strip()
        if art == "ergebnis" and "zaehler" in kennung:            # nur das Ergebnis des Tagging-Laufs
            info["ergebnis"] = kennung.get("inhalt", z)
            if kennung.get("ganz"):                        # Schritt 405: schon ein ganzer Satz, ohne „Ergebnis:“
                info["ergebnis_ganz"] = True
            info["fehler"], info["aktualisiert"] = kennung.get("fehler", 0), kennung.get("aktualisiert", 0)
            if kennung.get("nachgetragen"):                # Schritt 425: ohne KI mit den Ordner-Angaben ergänzt
                info["nachgetragen"] = kennung["nachgetragen"]
        elif art == "csv":
            info["csv"] = kennung.get("pfad", "")
        elif art == "rechtschreibung":                             # Schritt 79
            info["rechtschreibung"] = z
        elif art == "ortsdaten":                                   # Schritt 83
            info["ortsdaten"] = z
        elif art == "abbruch":
            info["abbruch"] = z
        elif art in ("ansehen", "gesichert"):
            info[art] = kennung.get("anzahl", 0)

    def zeige_zusammenfassung(self, dauer, gestoppt, gemerkt=None, vorspann=None):
        """Meldung am Ende eines Tagging-Laufs - muss mit OK bestätigt werden (Schritt 52).
        Schritt 336: gemerkt = gespeicherte Zusammenfassung eines Laufs vor dem Herunterfahren (info, modus,
        sicherung_an, ordner) - beim nächsten Start dieselbe Meldung; vorspann = Abschnitte davor („Der letzte Lauf ist
        heute um 09:11 fertig geworden …“, Ordner)."""
        if gemerkt:
            info, modus, sicherung_an = gemerkt["info"], gemerkt["modus"], gemerkt["sicherung_an"]
            ordner = gemerkt.get("ordner") or ft.BILD_ORDNER
        else:
            info = getattr(self, "lauf_info", {}) or {}
            modus, sicherung_an = getattr(self, "lauf_modus", "normal"), getattr(self, "lauf_sicherung_an", True)
            ordner = ft.BILD_ORDNER
        bericht = info.get("csv")
        # Nutzer 27.11.2026: Problemfotos gingen unter - gibt es welche, ist „Problemfotos ansehen (N)“ der blaue,
        # vorausgewählte Hauptknopf, sonst OK
        # Schritt 288: im Vergleichsmodus „Vergleich öffnen“ als Knopf statt nur im Text genannt
        vergleich = (modus == "vergleich" and bericht and os.path.isfile(ft.vergleich_pfad(ordner)))

        def aufbau(info, angesehen=False):
            """Alles, was davon abhängt, wie viele Problemfotos noch offen sind (Schritt 429)."""
            teile, _ = gui_texte.zusammenfassung_teile(info, modus, sicherung_an, dauer, gestoppt)
            problemfotos = info.get("ansehen") and modus == "normal"
            knoepfe = (([(_hl_text("abschluss", "problemfotos", anzahl=info['ansehen']), "problemfotos")]
                        if problemfotos else []) + weitere)
            # nach dem Ansehen ist OK der nächste Schritt - auch wenn noch Fotos offen sind (Nutzer 17.12.2026)
            haupt = 0 if problemfotos and not angesehen else len(knoepfe) - 1
            # Schritt 281, Nachtrag 3 (Nutzer 07.12.2026): Symbol und Überschrift in der Ampelfarbe (vorher orange/blau)
            stufe = gui_texte.ampel_stufe(teile[1:], gestoppt)
            farbe = {"rot": gui_stil.ROT, "gelb": gui_stil.TEXT, "gruen": gui_stil.GRUEN,
                     "info": gui_dialoge.REITER_FARBE}[stufe]
            return teile[0][1], dict(optionen=knoepfe, kopf_farbe=farbe, symbol="ampel_" + stufe, fokus=haupt,
                                     primaer=haupt, abschnitte=list(vorspann or []) + teile[1:])
        weitere = (([(_hl_text("abschluss", "vergleich"), "vergleich")] if vergleich else [])
                   # Schritt 328: „Übersicht ansehen“ statt „Bericht öffnen“ (der CSV-Bericht ist im Fenster einen Klick weit)
                   + ([(_hl_text("abschluss", "uebersicht"), "uebersicht")] if bericht else [])
                   + [(ft_sprache.text("allgemein", "ok"), None)])
        kopf, angaben = aufbau(info)
        rest = "\n\n".join(t if isinstance(t, str) else t[0] for _, t in angaben["abschnitte"])
        gemeldet = ft_problemfotos.offene_vom_letzten_lauf(ordner) if info.get("ansehen") and modus == "normal" else None

        def auffrischen(wert):
            """Schritt 429 (Nutzer 17.12.2026: Problemfotos abgearbeitet, „die Zahl 13 ist immer noch aktiv“)."""
            if wert != "problemfotos":
                return None
            offen = ft_problemfotos.offene_vom_letzten_lauf(ordner, gemeldet) if gemeldet else None
            erledigt = len(gemeldet) - len(offen) if offen is not None else 0
            return aufbau(dict(info, ansehen=0 if offen is not None and not offen
                               else max(0, info["ansehen"] - erledigt)), angesehen=True)[1]
        wahl = gui_dialoge.waehle_knopf(self.root, rest, angaben.pop("optionen"), kopf=kopf, auffrischen=auffrischen, **angaben,
                            # Schritt 401 (Nutzer 16.12.2026): Öffnen schließt die Meldung nicht mehr - nur OK. Während
                            # „Problemfotos“/„Lauf-Übersicht“ offen ist, tritt sie zurück (abschluss_fenster_oeffnen holt
                            # das Fenster nach vorne, Schritt 334).
                            oeffnen={
                                "problemfotos": lambda: self.abschluss_fenster_oeffnen("problemfotos", bericht,
                                                                                      ordner if gemerkt else None),
                                "uebersicht": lambda: self.abschluss_fenster_oeffnen("uebersicht", bericht),
                                "vergleich": lambda: self.vergleich_oeffnen(ordner if gemerkt else None)},
                            vorbei=self.lauf.laeuft)
        if not gemerkt and not getattr(self, "beendet", False) and not self.lauf.laeuft():   # 425: Programm schon zu
            self.status_leeren()
        return wahl

    def abschluss_fenster_oeffnen(self, wahl, bericht=None, ordner=None):
        """Schritt 334: Fenster „Problemfotos“ bzw. „Lauf-Übersicht“ nach einer Rückfrage öffnen und sicher nach vorne.
        ordner: Ordner des Laufs, wenn es nicht der eingestellte Bilderordner ist (Schritt 336)."""
        if wahl == "problemfotos":
            f = self.problemfotos_oeffnen(ordner) if ordner else self.problemfotos_oeffnen()
        elif bericht and os.path.isfile(bericht):
            f = self.lauf_uebersicht_oeffnen(bericht)
        else:
            messagebox.showerror(gui_einstellungen.TITEL, _hl_text("abschluss", "bericht_fehlt", pfad=bericht))
            return None
        self.werkzeug_nach_vorne(f)
        return f

    def werkzeug_nach_vorne(self, f):
        """Werkzeug-Fenster nach vorne holen und aktivieren (lift + focus_force) - und kurz danach noch einmal, falls
        Windows das Hauptfenster noch nachträglich aktiviert."""
        fenster = getattr(f, "fenster", None)
        if fenster is None:
            return
        gui_dialoge.werkzeug_vorne(fenster)                    # Schritt 443: gilt jetzt für alle Werkzeug-Fenster

    def ordner_gewechselt(self):
        """Schritt 288, Nachtrag 2 (Nutzer 07.12.2026, Bilderordner 2026\\12, unten noch Zahlen und Ausgabe des
        Laufs über 2026: „unten wird nichts gelöscht“): anderer Bilderordner = Zahlen auf „–“, Ausgabe des Laufs leer,
        „Bereit.“ - sie gehörten zum alten Ordner. Gleicher Ordner (auch nur anders geschrieben): nichts ändern."""
        alt = getattr(self, "status_ordner", None)
        if alt is None or self.lauf.laeuft():
            return
        neu = self.vars["BILD_ORDNER"].get().strip()
        if os.path.normcase(os.path.normpath(neu or ".")) == os.path.normcase(os.path.normpath(alt or ".")):
            return
        self.status_ordner = None
        for l in getattr(self, "status_werte", {}).values():
            l.configure(text="–")
        if hasattr(self, "taggen_stand_zeigen"):                # Schritt 308: Stand in der Seitenleiste gehört zum alten
            self._taggen_stand = (None, None)                   # Ordner
            self.taggen_stand_zeigen()
        w = self.ausgaben.get("lauf")
        if w is not None:
            w.configure(state="normal")
            w.delete("1.0", "end")
            w.configure(state="disabled")
        self.status_je_ausgabe.pop("lauf", None)
        if getattr(self, "status_besitzer", "lauf") == "lauf":
            self.status_leeren()

    def status_leeren(self):
        """Schritt 288, Nachtrag (Nutzer 07.12.2026: „Warum wird nach Abbruch unten der Status nicht gelöscht?“):
        nach der Meldung am Laufende Balken und Fortschrittszeile zurück auf „Bereit.“ - das Ergebnis steht in der
        Meldung, im Bericht und in der Ausgabe."""
        self.balken.stop()
        self.balken.configure(mode="determinate", value=0, maximum=1)
        self.balken.grid_remove()
        self.fortschritt_text.configure(text=ft_sprache.text("allgemein", "bereit"))
        for schl in ("rest", "noch"):                     # Schritt 363: „Noch zu tun“ ebenfalls zurück
            if schl in getattr(self, "status_werte", {}):
                self.status_werte[schl].configure(text="–")

    def starte_herunterfahren(self, dauer, gestoppt):
        """Nach dem Lauf herunterfahren (Schritt 53): Windows plant das Herunterfahren mit Vorwarnung; ein eigenes
        Fenster zählt herunter und kann abbrechen. Keine Zusammenfassung, die auf OK wartet - sie würde blockieren."""
        fehler = gui_system.herunterfahren_planen(gui_system.HERUNTERFAHREN_SEKUNDEN)
        if fehler:
            self.schreibe(_hl_text("herunterfahren", "fehler_zeile", fehler=fehler), {"stufe": "warnung"})
            messagebox.showerror(gui_einstellungen.TITEL, _hl_text("herunterfahren", "fehler", fehler=fehler))
            return self.zeige_zusammenfassung(dauer, gestoppt)
        self.schreibe(_hl_text("herunterfahren", "geplant", minuten=gui_system.HERUNTERFAHREN_SEKUNDEN // 60))
        # Schritt 332 (Nutzer 13.12.2026): der Übernacht-Lauf soll morgens nicht untergehen - beim nächsten Start fragen
        # Schritt 336 (Nutzer 13.12.2026: „Ich dachte mehr an das, was sonst am Ende eines Laufes kommt“): die ganze
        # Zusammenfassung mit merken - der nächste Start zeigt sie mit Problemfotos, Übersicht und Ergebnis
        _info = getattr(self, "lauf_info", {}) or {}
        ft_uebersicht.merke_lauf_vor_herunterfahren(_info.get("csv"), zusammenfassung={
            "info": _info, "modus": getattr(self, "lauf_modus", "normal"),
            "sicherung_an": getattr(self, "lauf_sicherung_an", True), "dauer": dauer, "gestoppt": gestoppt,
            "ordner": ft.BILD_ORDNER})
        d = tk.Toplevel(self.root)
        d.title(gui_einstellungen.TITEL)
        d.transient(self.root)
        d.resizable(False, False)
        d.attributes("-topmost", True)
        self.herunterfahren_fenster = d
        rahmen = ttk.Frame(d, padding=(18, 16, 18, 12))
        rahmen.pack(fill="both", expand=True)
        text, _ = gui_texte.zusammenfassung_lauf(getattr(self, "lauf_info", {}) or {}, getattr(self, "lauf_modus", "normal"),
                                       getattr(self, "lauf_sicherung_an", True), dauer, gestoppt)
        ende = time.time() + gui_system.HERUNTERFAHREN_SEKUNDEN
        schrift = tkfont.nametofont("TkDefaultFont").copy()
        schrift.configure(weight="bold", size=schrift.cget("size") + 2)
        uhr = ttk.Label(rahmen, text="", foreground=gui_system.WARN_ROT, font=schrift)
        uhr.pack(anchor="w", pady=(0, 10))
        ttk.Label(rahmen, text=text, wraplength=480, justify="left").pack(anchor="w")

        def abbrechen():
            fehler = gui_system.herunterfahren_abbrechen()
            if not fehler:
                ft_uebersicht.vergiss_lauf_vor_herunterfahren()      # jemand sitzt davor - morgen nicht fragen
            d.destroy()
            self.schreibe(_hl_text("herunterfahren", "abgebrochen") if not fehler else
                          _hl_text("herunterfahren", "nicht_abgebrochen_zeile", fehler=fehler),
                          {"stufe": "warnung"} if fehler else None)
            if fehler:
                messagebox.showerror(gui_einstellungen.TITEL, _hl_text("herunterfahren", "nicht_abgebrochen", fehler=fehler))
            else:
                self.zeige_zusammenfassung(dauer, gestoppt)

        k = ttk.Button(rahmen, text=_hl_text("herunterfahren", "knopf"), command=abbrechen)
        k.pack(anchor="e", pady=(16, 0))
        k.focus_set()
        d.protocol("WM_DELETE_WINDOW", abbrechen)               # Schließen-Kreuz = abbrechen (sicherer)
        self.herunterfahren_knopf = k                           # für Tests

        def zaehlen():
            if not d.winfo_exists():
                return
            rest = max(0, int(ende - time.time()))
            uhr.configure(text=_hl_text("herunterfahren", "uhr", zeit=f"{rest // 60}:{rest % 60:02d}"))
            d.after(1000, zaehlen)
        zaehlen()

    def nacht_lauf_melden(self):
        """Schritt 332 (Nutzer 13.12.2026): wurde der Rechner nach dem letzten Lauf heruntergefahren, beim Start EINMAL
        melden. Schritt 336 (Nutzer: „Ich dachte mehr an das, was sonst am Ende eines Laufes kommt … keine
        Zusammenfassung, keine Problemfotos“): dieselbe Zusammenfassung wie am Laufende, davor „Der letzte Lauf ist
        heute um 09:11 fertig geworden – danach wurde der Rechner heruntergefahren.“ und der Ordner."""
        lauf = ft_uebersicht.hole_lauf_nach_herunterfahren()
        if not lauf:
            return None
        z = lauf.get("zusammenfassung")
        ordner = (z or {}).get("ordner") or os.path.dirname(lauf["csv"])
        vorspann = [("modus", _hl_text("nacht", "text", wann=ft_uebersicht.wann_text(lauf["ende"]))),
                    ("ordner", (_hl_text("nacht", "ordner", ordner=gui_texte.kurzer_pfad(ordner)), ordner))]
        if z:
            return self.zeige_zusammenfassung(z["dauer"], z["gestoppt"], gemerkt=z, vorspann=vorspann)
        # Merkdatei einer älteren Fassung (nur Bericht und Zeit): kurze Frage wie in Schritt 332
        abschnitte = [("info", vorspann[0][1]), vorspann[1]]
        text = gui_dialoge.abschnitte_text(_hl_text("nacht", "kopf"), abschnitte)
        wahl = gui_dialoge.waehle_knopf(self.root, text, [(_hl_text("nacht", "ansehen"), True),
                                                          (_hl_text("nacht", "spaeter"), False)],
                                        kopf=_hl_text("nacht", "kopf"), kopf_farbe=gui_dialoge.REITER_FARBE,
                                        symbol="information", fokus=0, abschnitte=abschnitte, primaer=0)
        if wahl:                                  # Schritt 334: erst nach dem Schließen der Rückfrage, dann nach vorne
            self.root.after(120, lambda: self.abschluss_fenster_oeffnen("uebersicht", lauf["csv"]))
        return bool(wahl)

    def lauf_beendet(self):
        ft.LAUF_PAUSE = False                                      # Schritt 484: eine Pause endet mit dem Lauf
        self._pause_knoepfe_zeigen()                               # Schritt 486
        if hasattr(self, "nav_arbeit_zeigen"):
            self.nav_arbeit_zeigen(None)                          # Schritt 442
        try:
            self.verzeichnis_knopf_schalten()                     # Schritt 371
            if getattr(self, "aktive_seite", None) == "verzeichnis":
                self.vz_suchen()                                  # Schritt 561: Knöpfe wieder frei, Zahlen und Liste neu
        except (AttributeError, tk.TclError):
            pass
        if str(self.balken.cget("mode")) == "indeterminate":         # Dateinamen-Aufgabe: Balken voll stehen lassen
            self.balken.stop()
            self.balken.configure(mode="determinate", maximum=1, value=1)
        elif getattr(self, "such_phase", None) and not self.lauf.stopp_gewuenscht:     # Schritt 426: letzte Suche entfiel
            self.balken.configure(maximum=1, value=1)
        self.such_phase = None
        dauer = gui_texte.zeit_text(time.time() - self.start_zeit) if self.start_zeit else ""
        zusatz = _hl_text("fortschritt", "gestoppt") if self.lauf.stopp_gewuenscht else ""
        ergebnis = getattr(self, "ergebnis_text", "")
        self.fortschritt_text.configure(text=_hl_text("fortschritt", "fertig", dauer=dauer, zusatz=zusatz,
                                                      ergebnis=ergebnis))
        if "rest" in getattr(self, "status_werte", {}):
            self.status_werte["rest"].configure(text="–")
        if hasattr(self, "kpi_hervorheben"):
            self.kpi_hervorheben(False)
        vorher, self._kpi_gesamt_vorher = getattr(self, "_kpi_gesamt_vorher", None), None
        if vorher is not None and "gesamt" in self.status_werte:      # Schritt 444
            self.status_werte["gesamt"].configure(text=vorher)
        self.start_knopf.configure(state="normal")
        self.stopp_knopf.configure(state="disabled")
        self._gesichter_stopp("disabled")
        self._tiere_stopp("disabled")
        self.setze_dateinamen_knoepfe("normal")
        self.uebrig_zeigen()                                   # Schritt 158: „Ordner bereinigen“, Schritt 2
        # Schritt 162/163: Zahl-Schild „Gesichter“ nach JEDER Aufgabe - Lauf (Gesichter gleich mitsuchen), aber auch
        # „Ordner bereinigen“ (Gesichter-Daten hängen an den Dateipfaden)
        self.gesichter_status_zeigen(erzwingen=True)
        self.tiere_status_zeigen(erzwingen=True)                # Schritt 188: Zahl-Schild „Haustiere“
        # Schritt 402: hat die Aufgabe Ordner-Angaben in die Fotos geschrieben, verschwindet das gelbe „!“
        try:
            self.ordner_angaben_punkte_auffrischen()
        except (AttributeError, tk.TclError):
            pass
        self.ergebnis_text = ""
        if self.schliessen_nach_ende and getattr(self, "_schliessen_erneut_fragen", False):
            self.schliessen_nach_ende = self._schliessen_erneut_fragen = False   # Schritt 199: nächstes Fenster fragen
            self.root.after(50, self.beim_schliessen)
            return
        if self.schliessen_nach_ende:
            gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)   # Schritt 88: wie beim normalen Schließen
            self.fenster_merken()
            self.alles_beenden()
            return
        # Schritt 199 (Code-Prüfung): offene Fenster „Gesichter/Tiere zuordnen“ nach einem Lauf (die Suche am Laufende
        # hat geänderte Fotos neu untersucht: neue IDs, übertragene Entscheidungen) und nach Werkzeugen (Lauf
        # rückgängig, Ordner bereinigen) neu laden - sonst arbeiteten sie mit veralteten Daten weiter
        if getattr(self, "aufgabe_art", "") == "lauf" or self.log is self.ausgaben.get("werkzeuge"):
            for name in ("gesichter_fenster", "tiere_fenster"):
                fz = getattr(self, name, None)
                try:
                    if fz and fz.fenster.winfo_exists():
                        fz.neu_laden()
                except tk.TclError:
                    pass
        if getattr(self, "automatisch_eingeklappt", False):       # Schritt 58/370: nur zurück, was der Start einklappte
            self.automatisch_eingeklappt = False
            self.einstellungen_umschalten(True)
        # Schritt 396: vor der Meldung am Ende - dahinter ist die Seite schon wieder ganz zu sehen
        # Schritt 397: ohne Ergebniszeile („Nichts rückgängig zu machen …“) die letzte Zeile des Protokolls dazu
        letzte = "" if ergebnis else next((z.strip() for z in reversed(self.log.get("1.0", "end").splitlines())
                                           if z.strip()), "")
        self.protokoll_nach_aufgabe(mit_fehlern=bool(self.log.tag_ranges("fehler")),
                                    ergebnis=" – ".join(t for t in (str(self.fortschritt_text.cget("text")), letzte) if t))
        if getattr(self, "aufgabe_art", "") == "lauf":
            self.aufgabe_art = None
            fenster = getattr(self, "problem_fenster", None)
            if fenster and fenster.fenster.winfo_exists():       # Schritt 69: neue Befunde sofort zeigen
                fenster.neu_laden()
            gestoppt = self.lauf.stopp_gewuenscht
            herunter, self.lauf_herunterfahren = getattr(self, "lauf_herunterfahren", False), False
            self.herunterfahren.set(False)                     # gilt nur für diesen einen Lauf
            if herunter and not gestoppt:                      # selbst gestoppt = jemand sitzt davor
                self.root.after(50, lambda: self.starte_herunterfahren(dauer, gestoppt))
            else:
                self.root.after(50, lambda: self.zeige_zusammenfassung(dauer, gestoppt))
        if hasattr(self, "pruefung_veraltet"):                   # Schritt 430: „Ordner prüfen“ gilt nicht mehr
            self.pruefung_veraltet()
        nachher, self.nach_ende = getattr(self, "nach_ende", None), None
        if nachher:
            nachher()
        if hasattr(self, "sicherungen_nach_aufgabe") and not self.lauf.laeuft():      # Schritt 538
            self.sicherungen_nach_aufgabe()

    def _ausgabe_fuer(self, art, nur_zeigen=False):
        """Schritt 86: Ausgabe „lauf“ oder „gesichter“ sichtbar machen (an derselben Stelle, gleicher Rollbalken);
        ohne nur_zeigen schreibt die nächste Aufgabe auch hinein."""
        w = self.ausgaben[art]
        if not nur_zeigen:
            self.log = w
            self._status_merken()
            self.status_besitzer = art                         # Schritt 95: Fortschrittszeile gehört dieser Ausgabe
            seite = getattr(self, "aktive_seite", None)        # Schritt 151: Protokoll der Werkzeug-Seite aufklappen
            if seite in getattr(self, "protokoll_offen", {}):
                self.protokoll_fuer_aufgabe(seite)             # Schritt 396: danach wieder zu, wenn der Platz fehlt
        elif (art != self.status_besitzer and hasattr(self, "balken") and hasattr(self, "lauf")
              and not self.lauf.laeuft()):
            self._status_merken()                              # Schritt 95: Fortschrittszeile je Ausgabe tauschen
            # Schritt 159: noch nichts gelaufen = „Bereit.“ ohne Balken (vorher leere Zeile unter „Protokoll“)
            text, wert, hoechst, sichtbar = self.status_je_ausgabe.get(art, (ft_sprache.text("allgemein", "bereit"), 0, 100, False))
            self.balken.stop()
            self.balken.configure(mode="determinate", value=wert, maximum=hoechst)
            if sichtbar:
                self.balken.grid()
            else:
                self.balken.grid_remove()
            self.fortschritt_text.configure(text=text)
            self.status_besitzer = art
        if not w.winfo_manager():
            for andere in self.ausgaben.values():
                if andere is not w and andere.winfo_manager():
                    andere.grid_remove()
            w.grid(row=0, column=0, sticky="nsew")
            self.ausgabe_balken.configure(command=w.yview)
            w.configure(yscrollcommand=self.ausgabe_balken.set)

    def _status_merken(self):
        """Schritt 95: Fortschrittszeile und Balken der Ausgabe merken, der sie gerade gehören."""
        try:
            self.status_je_ausgabe[self.status_besitzer] = (self.fortschritt_text.cget("text"),
                                                            float(self.balken.cget("value")),
                                                            float(self.balken.cget("maximum")),
                                                            bool(self.balken.winfo_manager()))
        except (tk.TclError, ValueError):
            pass

    def _starte_aufgabe(self, funktion, titel, nach_ende=None, ausgabe="werkzeuge"):
        self._ausgabe_fuer(ausgabe)                                # Schritt 86
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.aufgabe_art = "aufgabe"                           # keine Lauf-Zusammenfassung am Ende
        self.aufgabe_pausierbar = False                        # Schritt 489: setzen die Aufgaben mit Pause danach
        self.aufgabe_stopp_unten, self.aufgabe_uhr = False, ft_zahlen.Restzeit()      # Schritt 534: aufgabe_mit_stopp
        self.aufgabe_restzeit = False                          # Schritt 547: auch beim Schreiben der Namen
        ft.LAUF_PAUSE = False                                  # Schritt 484
        self.aufgabe_titel = titel                             # Schritt 482: für die Rückfrage beim Schließen
        self.balken.configure(mode="indeterminate", value=0, maximum=100)
        self.balken.grid()                                     # Schritt 159: erst ab dem ersten Vorgang sichtbar
        self.balken.start(15)                                  # läuft, solange die Aufgabe arbeitet
        self.start_zeit, self.erstes_bild_zeit = time.time(), None
        self.ergebnis_text = ""
        self.such_phase = None                                 # Schritt 426
        self.fortschritt_text.configure(text=titel + " ...")
        self.start_knopf.configure(state="disabled")
        self.stopp_knopf.configure(state="disabled")
        self.setze_dateinamen_knoepfe("disabled")
        # Schritt 370 (Nutzer-Bild 13.12.2026: Tag-Editor schreibt 575 Fotos, die Optionen bleiben offen - „hier könnte es
        # aber auch einklappen“): wie beim Lauf - Ausgabe bekommt die ganze Höhe, am Ende wieder aufklappen
        if ausgabe == "werkzeuge" and self.einstellungen_sichtbar():
            self.automatisch_eingeklappt = True
            self.einstellungen_umschalten(False)
        self.nach_ende = nach_ende
        self.lauf.starte(funktion)
        self._arbeit_in_seitenleiste(ausgabe)

    def aufgabe_mit_stopp(self):
        """Schritt 534 (Nutzer 28.12.2026: „Beim Löschen der Tags kommt ein Fortschrittsbalken? Oder das Statusfeld?“): nach
        _starte_aufgabe - „❚❚ Pause“ und „■ Stoppen“ neben der Statuszeile auch auf der eigenen Seite, dazu die Restzeit. Der Knopf auf
        der Seite rutschte aus dem Bild, sobald das Protokoll aufging."""
        self.aufgabe_stopp_unten = self.aufgabe_pausierbar = self.aufgabe_restzeit = True
        self.stopp_knopf.configure(state="normal")
        self.status_knoepfe_zeigen()

    def _arbeit_in_seitenleiste(self, ausgabe):
        """Schritt 442: „…“ in der Seitenleiste. „werkzeuge“ gehört mehreren Seiten - dort gilt die, die gleich zu sehen ist
        (nach „In die Fotos schreiben …“ wechselt das Programm erst noch die Seite)."""
        if not hasattr(self, "nav_arbeit_zeigen"):
            return
        fest = {"lauf": "taggen", "gesichter": "gesichter", "tiere": "haustiere", "pruefen": "pruefen",
                "verzeichnis": "verzeichnis"}.get(ausgabe)

        def zeigen():
            if self.lauf.laeuft():
                self.nav_arbeit_zeigen(fest or self.aktive_seite)
        zeigen()
        if not fest:
            self.root.after_idle(zeigen)
