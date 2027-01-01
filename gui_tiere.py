"""Fotiqueta: Seite „Haustiere“ und Fenster „Tiere zuordnen“ (seit Schritt 188).

Teil der Oberfläche (Fotiqueta.py). Namen anderer Module werden als gui_modul.NAME angesprochen (jeder Name steht in
genau einem Modul). Das Fenster ist das Fenster „Gesichter zuordnen“ (gui_gesichter.GesichterFenster) mit anderen
Texten, eigener Datenquelle (ft_tiere) und eigenem Schreibweg (nur Tags „Haustiere/Name“, kein Rahmen).
"""
import hashlib
import os
import threading
import time
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung
import ft_tiere                        # Haustiere (Schritte 186-188)
import ft_gesichter                    # externe Prüfung 15.12.2026: bilder_unter (gemeinsame Dateisuche)
import ft_sprache                      # Schritt 216: Texte der Seite aus sprachen\<kürzel>\seite_haustiere.json
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    from tkinter import ttk, messagebox
except ImportError:                    # pragma: no cover
    tk = ttk = messagebox = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_texte
import gui_gesichter
import gui_stil


TIER_FELDER_SEITE = ("TIER_MIN_PX", "TIER_MIN_SCHAERFE", "TIER_VORSCHLAEGE", "TIER_GRUPPIERUNG")


def tierbild_pfad(name):
    return os.path.join(ft_tiere.daten_ordner(), "tier_bilder",
                        hashlib.sha1(name.encode("utf-8")).hexdigest()[:16] + ".jpg")


class TiereFenster(gui_gesichter.GesichterFenster):
    """Fenster „Tiere zuordnen“: Gruppen ähnlicher Tiere benennen, Vorschläge bestätigen, „In Fotos schreiben“
    (Tag „Haustiere/Name“). Bedienung, Tasten und Großansicht wie bei den Gesichtern."""
    SEITE = "haustiere"
    # Schritt 215: Texte der Art „tiere“ aus sprachen\<kürzel>\gesichter.json (vorher hier fest eingetragen)
    ART = "tiere"
    T = gui_gesichter.gesichter_texte("tiere")

    def vorschlaege_klasse(self):
        return ft_tiere.TierVorschlaege

    def bild_pfad(self, name):
        return tierbild_pfad(name)

    def groesse_text(self, g):
        schaerfe = g.get("schaerfe", -1)
        return (self.art_text("groesse", px=ft_zahlen.zahl(round(g["seite"])))
                + (self.art_text("schaerfe_zusatz", wert=ft_zahlen.zahl(round(schaerfe)))
                   if schaerfe is not None and schaerfe >= 0 else ""))

    def namen_schreiben(self, od, vs):
        return ft_tiere.schreibe_namen(od, vs)

    def aufgabe(self, funktion, titel, nach_ende=None):
        self.app._tiere_aufgabe(funktion, titel, nach_ende=nach_ende, pause=True)
        self.app.aufgabe_restzeit = True                       # Schritt 547

    def seite_auffrischen(self):
        self.app.tiere_status_zeigen(erzwingen=True)


def _sh_text(*pfad, **werte):
    """Schritt 216 (Regel 8): Texte der Seite „Haustiere“."""
    return ft_sprache.text("seite_haustiere", *pfad, **werte)


class SeiteHaustiere:
    """Seite „Haustiere“ (Schritt 188) - Teil des Hauptfensters (App erbt davon). Ablauf in zwei Schritten wie bei den
    Gesichtern: Tiere suchen, Tiere zuordnen (dort auch schreiben)."""

    def baue_seite_haustiere(self, seite, werte):
        S = gui_stil
        g = self.gruppe(seite, _sh_text("gruppe_schritte"), 0, "voll")
        ttk.Label(g, text=_sh_text("erklaerung"),
                  foreground=S.GRAU, wraplength=S.px(900)).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.ts_schritte = tk.Frame(g, bg=S.KARTE)
        self.ts_schritte.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(S.px(4), 0))
        self.ts_karten = {}
        for i, (schl, nr, befehl) in enumerate((("suchen", "1", self.tiere_suchen),
                                                ("zuordnen", "2", self.tiere_oeffnen))):
            titel, text, hilfe = (_sh_text("schritte", schl, "titel"), _sh_text("schritte", schl, "text"),
                                  _sh_text("schritte", schl, "hilfe"))
            self.ts_schritte.columnconfigure(i, weight=1, uniform="schritt")
            f = tk.Frame(self.ts_schritte, bg=S.KPI_GRUND, highlightthickness=1, highlightbackground=S.RAND)
            f.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else S.px(6), 0))
            kopf = tk.Frame(f, bg=S.KPI_GRUND)
            kopf.pack(fill="x", padx=S.px(12), pady=(S.px(8), 0))
            l_nr = tk.Label(kopf, text=nr, font=(S.SCHRIFT, 15, "bold"), fg="#7f8aa0", bg=S.KPI_GRUND)
            l_nr.pack(side="left")
            schild = tk.Label(kopf, text="", font=(S.SCHRIFT, 8, "bold"), padx=6, pady=1, bg=S.KPI_GRUND)
            schild.pack(side="right")
            l_text = tk.Label(f, text=text, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KPI_GRUND, anchor="w")
            l_text.pack(fill="x", padx=S.px(12))
            knopf = S.Knopf(f, titel, befehl, hinweis=hilfe)
            knopf.pack(anchor="w", padx=S.px(12), pady=(S.px(6), S.px(10)))
            self.ts_karten[schl] = (f, kopf, l_nr, schild, l_text, knopf)
        self.ts_status_zeile = tk.Frame(g, bg=S.KPI_GRUND)
        self.ts_status_zeile.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(S.px(10), 0))
        self.tiere_status = tk.Label(self.ts_status_zeile, text="", font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KPI_GRUND,
                                     padx=10, pady=6, justify="left", anchor="w")
        self.tiere_status.pack(side="left")
        self.ts_weiter = tk.Label(self.ts_status_zeile, text="", font=(S.SCHRIFT, 9, "bold", "underline"), fg=S.AKZENT,
                                  bg=S.KPI_GRUND, cursor="hand2", padx=4)
        self.ts_weiter.pack(side="left")
        self.ts_weiter.bind("<Button-1>", lambda e: getattr(self, "_ts_weiter_aktion", None) and self._ts_weiter_aktion())
        # Schritt 193: „Stoppen“ statt „Suchen stoppen“ - der Knopf erscheint auch beim Lernen und Schreiben
        # Schritt 486 (Nutzer 19.12.2026: „Tiere Suchen?“): links „❚❚ Pause“ (nur beim Suchen und Lernen), rechts Stopp
        lk = ttk.Frame(g)
        lk.grid(row=3, column=0, columnspan=3, sticky="w", pady=(S.px(8), 0))
        self.tiere_pause_knopf = self.pause_knopf_bauen(lk)
        self.tiere_stopp_knopf = ttk.Button(lk, text=_sh_text("stopp", "text"), style="Stopp.TButton", command=self.stoppen,
                                            state="disabled")
        self.tiere_stopp_knopf.pack(side="left")
        lk.grid_remove()                                   # nur sichtbar, solange gesucht/gelernt/geschrieben wird
        gui_dialoge.Hinweis(self.tiere_stopp_knopf, _sh_text("stopp", "hinweis"))
        if "BILD_ORDNER" in self.vars:
            self.vars["BILD_ORDNER"].trace_add("write", lambda *_: self._ts_feld_geaendert())

        g = self.gruppe(seite, _sh_text("gruppe_taggen"), 1, 0)
        hz = ttk.Frame(g)
        hz.grid(row=0, column=0, columnspan=3, sticky="w", pady=1)
        self.kurzfeld(hz, "TIERE_IM_LAUF", werte)
        vz = ttk.Frame(g)                                  # Schritt 189: „… auch im Vergleichsmodus“ (wie Gesichter)
        vz.grid(row=1, column=0, columnspan=3, sticky="w", pady=1)
        im_vergleich = self.kurzfeld(vz, "TIERE_IM_VERGLEICH", werte)

        def vergleich_freigeben(*_):
            try:
                im_vergleich.configure(state="normal" if self.vars["TIERE_IM_LAUF"].get() else "disabled")
            except tk.TclError:
                pass
        self.vars["TIERE_IM_LAUF"].trace_add("write", vergleich_freigeben)
        vergleich_freigeben()
        ttk.Label(g, text=_sh_text("nichts_geschrieben"), foreground=S.GRAU,
                  wraplength=S.px(420)).grid(row=2, column=0, columnspan=3, sticky="w", pady=(2, 0))

        g = self.gruppe(seite, _sh_text("gruppe_anzeige"), 1, 1)
        self.feld(g, "TIER_MIN_PX", 0, werte, beschriftung=gui_einstellungen.BESCHRIFTUNG["TIER_MIN_PX"] + ":")
        self.feld(g, "TIER_MIN_SCHAERFE", 1, werte,                   # Schritt 191 (gleich zu den Gesichtern)
                  beschriftung=gui_einstellungen.BESCHRIFTUNG["TIER_MIN_SCHAERFE"] + ":")
        paare = (("TIER_VORSCHLAEGE", _sh_text("regler", "vorsichtig"), _sh_text("regler", "grosszuegig")),
                 ("TIER_GRUPPIERUNG", _sh_text("regler", "streng"), _sh_text("regler", "locker")))
        breite_links = max(len(p[1]) for p in paare)
        self.tiere_regler = {}
        for z, (k, links, rechts) in enumerate(paare, 2):
            ttk.Label(g, text=gui_einstellungen.BESCHRIFTUNG[k] + ":").grid(row=z, column=0, sticky="w", pady=3)
            zz = ttk.Frame(g)
            zz.grid(row=z, column=1, columnspan=2, sticky="w", padx=(6, 0))
            self.vars[k] = tk.IntVar(value=int(werte[k] or 0))
            ttk.Label(zz, text=links, width=breite_links, anchor="e", foreground=S.GRAU).pack(side="left")
            s = S.regler(zz, self.vars[k], hinweis=next(f[3] for f in gui_einstellungen.FELDER if f[0] == k))
            s.pack(side="left", padx=8)
            ttk.Label(zz, text=rechts, foreground=S.GRAU).pack(side="left")
            self.tiere_regler[k] = s

        def standard():
            for k in TIER_FELDER_SEITE:
                self.vars[k].set(gui_einstellungen.STANDARD[k] if k.startswith("TIER_MIN")
                                 else int(gui_einstellungen.STANDARD[k]))
        b = ttk.Button(g, text=_sh_text("standard"), command=standard)
        b.grid(row=4, column=0, sticky="w", pady=(6, 0))
        gui_dialoge.Hinweis(b, _sh_text("standard_hinweis"))

        g = self.gruppe(seite, _sh_text("gruppe_lernen"), 2, "voll")    # Doku-Runde 201: allgemeiner
        ttk.Label(g, text=_sh_text("datenschutz"),
                  wraplength=S.px(900), foreground=S.GRAU).grid(row=0, column=0, columnspan=3, sticky="w")
        z = ttk.Frame(g)
        z.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 4))
        b = self.ts_lernen_knopf = ttk.Button(z, text=_sh_text("lernen", "text"), command=self.tiere_lernen)
        b.pack(side="left")
        gui_dialoge.Hinweis(b, _sh_text("lernen", "hinweis"))
        b = self.ts_loeschen_knopf = ttk.Button(z, text=_sh_text("loeschen", "text"), command=self.tiere_daten_loeschen)
        b.pack(side="left", padx=(8, 0))
        gui_dialoge.Hinweis(b, _sh_text("loeschen", "hinweis"))
        self.feld(g, "TIERE_ELTERNTAG", 2, werte, breite=14,
                  beschriftung=gui_einstellungen.BESCHRIFTUNG["TIERE_ELTERNTAG"] + ":")
        self.root.after(600, self.tiere_status_zeigen)

    # ---------- Aufgaben
    def _tiere_vorbereiten(self, ordner_noetig=True):
        """Einstellungen übernehmen, ExifTool und Modelle prüfen. True = es kann losgehen."""
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _sh_text("lauf_laeuft"))
            return False
        werte = self.werte()
        fehler = gui_einstellungen.uebernehme_einstellungen(werte)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _sh_text("korrigieren", liste="\n- ".join(fehler)))
            return False
        gui_einstellungen.speichere_einstellungen(werte, self.einstellungs_pfad)
        ok, grund = ft_tiere.verfuegbar()
        if not ok:
            messagebox.showerror(gui_einstellungen.TITEL, _sh_text("nicht_verfuegbar", grund=grund))
            return False
        pfad, info = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad",
                                                                          werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(gui_einstellungen.TITEL, _sh_text("exiftool", info=info))
            return False
        if ordner_noetig and not os.path.isdir(ft.BILD_ORDNER or ""):
            messagebox.showerror(gui_einstellungen.TITEL, _sh_text("kein_ordner", ordner=ft.BILD_ORDNER or _sh_text("leer")))
            return False
        return True

    def _tiere_aufgabe(self, funktion, titel, nach_ende=None, pause=False):
        ft.ABBRUCH_ANGEFORDERT = False
        self._starte_aufgabe(funktion, titel, nach_ende=nach_ende, ausgabe="tiere")   # Schritt 199: eigenes Protokoll
        self.aufgabe_pausierbar = pause                        # Schritt 489
        self.stopp_knopf.configure(state="normal")
        self._tiere_stopp("normal", pause=pause)

    def _tiere_stopp(self, zustand, pause=False):
        """Schritt 486: Stopp und (nur beim Suchen/Lernen, pause=True) „❚❚ Pause“ links davon - nur während der Aufgabe."""
        knopf = getattr(self, "tiere_stopp_knopf", None)
        if knopf is not None:
            try:
                knopf.configure(state=zustand)
                p = getattr(self, "tiere_pause_knopf", None)
                if str(zustand) == "normal":
                    knopf.master.grid()
                    if p is not None:
                        p.pack(side="left", padx=(0, gui_stil.px(8)), before=knopf) if pause else p.pack_forget()
                        self._pause_knoepfe_zeigen()
                else:
                    knopf.master.grid_remove()
            except tk.TclError:
                pass

    def tiere_suchen(self, danach_oeffnen=True):
        if not self._tiere_vorbereiten():
            return
        ordner = ft.BILD_ORDNER

        def arbeit():
            od = ft_tiere.TierDaten(ordner)
            n = od.suche(abbruch=lambda: ft.ABBRUCH_ANGEFORDERT)
            t = len(od.g)                                      # Schritt 199: Einzahl/Mehrzahl
            ft_ausgabe.zeile(_sh_text("ergebnis_suchen", fotos=_sh_text("anzahl_fotos", anzahl=n), tiere=_sh_text("anzahl_tiere", anzahl=t)),
                             art="ergebnis", fehler=0)                 # Schritt 211: Kennung
        self._tiere_aufgabe(arbeit, _sh_text("aufgabe_suchen"),
                            nach_ende=(lambda: self.tiere_oeffnen(suchen=False)) if danach_oeffnen else None, pause=True)

    def tiere_lernen(self):
        if not self._tiere_vorbereiten(ordner_noetig=False):
            return
        bib = ft.FOTO_BIBLIOTHEK
        if not bib or not os.path.isdir(bib):
            messagebox.showerror(gui_einstellungen.TITEL, _sh_text("bibliothek_noetig"))
            return

        def arbeit():
            gelesen, zu_lernen, gesamt, namen = ft_tiere.lerne_bibliothek(bib, abbruch=lambda: ft.ABBRUCH_ANGEFORDERT)
            tiere = _sh_text("anzahl_tiere", anzahl=gesamt)          # Schritt 199/216: Einzahl/Mehrzahl
            if zu_lernen is None:
                ft_ausgabe.zeile(_sh_text("ergebnis_gestoppt", tiere=tiere), art="ergebnis", fehler=0)
            else:
                ft_ausgabe.zeile(_sh_text("ergebnis_lernen", gelesen=ft_zahlen.zahl(gelesen),
                                     fotos=_sh_text("anzahl_fotos", anzahl=zu_lernen), tiere=tiere,
                                     namen=_sh_text("anzahl_namen", anzahl=namen)), art="ergebnis", fehler=0)
        self._tiere_aufgabe(arbeit, _sh_text("aufgabe_lernen"), pause=True)

    def tiere_oeffnen(self, suchen=True):
        """Fenster „Tiere zuordnen“ für den Bilderordner; noch nicht untersuchte Fotos werden vorher gesucht."""
        if not self._tiere_vorbereiten():
            return None
        od = ft_tiere.TierDaten(ft.BILD_ORDNER)
        dateien = ft_gesichter.bilder_unter(ft.BILD_ORDNER)     # externe Prüfung 15.12.2026
        offen = [p for p in dateien if od.braucht_suche(p)] if suchen else []
        if offen:
            # Schritt 285: beschriftete Knöpfe statt Ja/Nein/Abbrechen
            kopf, teile, ja, nein = gui_texte.suche_frage_teile("tiere", gui_texte.tiere_suche_frage(len(offen), len(dateien)))
            wahl = gui_dialoge.dreifach_frage(self.root, kopf, teile, ja, nein)
            if wahl is None:
                return None
            if wahl:
                self.tiere_suchen()                            # öffnet danach selbst
                return None
        f = getattr(self, "tiere_fenster", None)
        if f and f.fenster.winfo_exists():
            f.neu_laden(od)                                    # Schritt 199: auch nach Wechsel des Bilderordners
            gui_dialoge.werkzeug_vorne(f.fenster)               # Schritt 443
            return f
        self.tiere_fenster = TiereFenster(self, od)
        return self.tiere_fenster

    def tiere_daten_loeschen(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _sh_text("aufgabe_laeuft"))
            return
        if not messagebox.askyesno(gui_einstellungen.TITEL, _sh_text("loeschen_frage"),
                                   icon="warning"):
            return
        f = getattr(self, "tiere_fenster", None)
        if f and f.fenster.winfo_exists():
            f.fenster.destroy()
        n, uebrig = ft_tiere.loesche_lernsammlung()
        # Schritt 193 (Code-Prüfung): ehrlich sagen, dass Kopien in den automatischen Sicherungen vor einem Import
        # bleiben (Tier-Daten kommen in jede Sicherung; sie zu löschen würde die Einstellungs-Sicherungen mitnehmen)
        kopien = _sh_text("kopien")
        if uebrig:
            messagebox.showwarning(gui_einstellungen.TITEL, _sh_text("nicht_geloescht", anzahl=len(uebrig),
                                                              dateien=_sh_text("anzahl_dateien", anzahl=n),
                                                              ordner=ft_tiere.daten_ordner()) + kopien)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _sh_text("geloescht", dateien=_sh_text("anzahl_dateien", anzahl=n)) + kopien)
        self.tiere_status_zeigen(erzwingen=True)

    # ---------- Stand der Schritte und Zahl-Schild
    @staticmethod
    def tiere_stand(ordner, abbruch=None):
        """Stand der zwei Schritte (ohne Fenster, auch im Hintergrund): Fotos im Bilderordner, davon noch nicht
        durchsucht, offene Tiere (Tiere, Fotos), gelernte Tiere/Namen. abbruch() = überholt -> None."""
        abbruch = abbruch or (lambda: False)
        st = {"verfuegbar": True, "grund": "", "gelernt": 0, "namen": 0, "ordner": bool(ordner and os.path.isdir(ordner)),
              "dateien": 0, "nicht_durchsucht": 0, "offen": (0, 0), "gefunden": 0}
        ok, grund = ft_tiere.verfuegbar()
        if not ok:
            st.update(verfuegbar=False, grund=grund)
            return st
        try:
            s = ft_tiere.lade_sammlung()
            st["gelernt"], st["namen"] = len(s["name"]), len(set(s["name"]))
        except Exception as e:
            st["grund"] = _sh_text("lernsammlung_fehler", fehler=e)
        if st["ordner"]:
            dateien = ft_gesichter.bilder_unter(ordner, abbruch)   # externe Prüfung 15.12.2026
            if dateien is None:
                return None
            st["dateien"] = len(dateien)
            if not ft_tiere.hat_daten(ordner):
                st["nicht_durchsucht"] = len(dateien)
                return st
            od = ft_tiere.TierDaten(ordner)
            st["nicht_durchsucht"] = sum(1 for p in dateien if od.braucht_suche(p))
            st["gefunden"] = len(od.g)
            if abbruch():
                return None
            if st["dateien"] > st["nicht_durchsucht"]:
                try:
                    st["offen"] = tuple(ft_tiere.TierVorschlaege(od).offen_zahl())
                except Exception:
                    pass
        return st

    def _ts_feld_geaendert(self):
        if getattr(self, "_ts_warten", None):
            self.root.after_cancel(self._ts_warten)
        self._ts_warten = self.root.after(700, self.tiere_status_zeigen)

    def _ts_feld_werte(self):
        """Schritt 199: aktuelle Anzeige-Einstellungen der Seite (für den Vergleich gleicher Anfragen)."""
        werte = []
        for k in TIER_FELDER_SEITE:
            try:
                werte.append(str(self.vars[k].get()).strip() if k in self.vars else "")
            except tk.TclError:
                werte.append("")
        return tuple(werte)

    def _ts_einstellungen_uebernehmen(self):
        for k in TIER_FELDER_SEITE:
            if k in self.vars:
                try:
                    setattr(ft, k, gui_einstellungen.einlesen(k, "int", str(self.vars[k].get()).strip()))
                except (ValueError, tk.TclError):
                    pass

    def tiere_status_zeigen(self, erzwingen=False):
        """Stand im Hintergrund ermitteln und die Schritte zeigen. Nie während eines Laufs; außerhalb der Seite
        „Haustiere“ nur, wenn der Bilderordner schon nach Tieren durchsucht wurde (Zahl-Schild)."""
        if not hasattr(self, "ts_karten"):
            return
        if hasattr(self, "lauf") and self.lauf.laeuft():
            self._ts_nr = getattr(self, "_ts_nr", 0) + 1
            return
        ordner = self._gs_pfad("BILD_ORDNER")
        if getattr(self, "aktive_seite", None) != "haustiere" and not ft_tiere.hat_daten(ordner):
            self._ts_nr = getattr(self, "_ts_nr", 0) + 1
            self.setze_nav_zahl("haustiere", 0)
            return
        # Schritt 199 (Code-Prüfung): Anfrage = Ordner + Anzeige-Einstellungen; eine GLEICHE Anfrage während einer
        # laufenden Ermittlung wird übergangen (vorher wurde das fertige Ergebnis verworfen und alles neu gerechnet)
        eingabe = (ordner, self._ts_feld_werte())
        t = getattr(self, "_ts_thread", None)
        if t is not None and t.is_alive():
            if eingabe != getattr(self, "_ts_eingabe", None):
                if ordner != (getattr(self, "_ts_eingabe", None) or (None,))[0]:
                    self._ts_nr = getattr(self, "_ts_nr", 0) + 1
                self._ts_nochmal = True
            elif erzwingen:
                self._ts_nochmal = True
            return
        if (not erzwingen and eingabe == getattr(self, "_ts_eingabe", None)
                and time.time() - getattr(self, "_ts_fertig_zeit", 0) < self.GS_FRISCH_S):
            return
        self._ts_nochmal = False
        self._ts_einstellungen_uebernehmen()
        self._ts_nr = getattr(self, "_ts_nr", 0) + 1
        self._ts_eingabe = eingabe
        nr, ergebnis = self._ts_nr, {}
        try:
            self.tiere_status.configure(text=_sh_text("stand_ermittelt"), fg=gui_stil.GRAU)
        except tk.TclError:
            return

        def arbeit():
            try:
                ergebnis["st"] = self.tiere_stand(ordner, abbruch=lambda: self._ts_nr != nr)
            except Exception as e:
                ergebnis["st"] = {"verfuegbar": False, "grund": str(e)}

        def abholen():
            if "st" not in ergebnis or th.is_alive():
                self.root.after(150, abholen)
                return
            self._ts_fertig_zeit = time.time()
            if getattr(self, "_ts_nochmal", False):
                self._ts_nochmal = False
                self.tiere_status_zeigen(erzwingen=True)
            elif nr == self._ts_nr and ergebnis["st"] is not None:
                self.tiere_schritte_zeigen(ergebnis["st"])
        th = self._ts_thread = threading.Thread(target=arbeit, daemon=True)
        th.start()
        self.root.after(150, abholen)

    def tiere_schritte_zeigen(self, st):
        """Erledigt grün, offen rot, „N offen“ blau; der nächste offene Schritt blau umrahmt; Statuszeile mit
        „Weiter …“; Zahl-Schild „Haustiere“ = offene Tiere."""
        S, z = gui_stil, ft_zahlen.zahl
        self._ts_stand = st
        n_offen = 0
        if not st.get("verfuegbar", True):
            zustaende = {"suchen": ("warten", "–"), "zuordnen": ("warten", "–")}
            text, art, weiter, aktion = _sh_text("status", "nicht_verfuegbar", grund=st.get("grund", "")), "fehler", "", None
        else:
            nd, dateien = st["nicht_durchsucht"], st["dateien"]
            n_offen, f_offen = st["offen"]
            if not st["ordner"]:
                s1 = ("warten", _sh_text("schild", "ordner_fehlt"))
            elif not dateien:
                s1 = ("warten", _sh_text("schild", "keine_fotos"))
            elif nd:
                s1 = ("offen", _sh_text("schild", "offen_fotos", anzahl=z(nd), fotos=_sh_text("anzahl_fotos", anzahl=dateien)))
            else:
                s1 = ("ok", _sh_text("schild", "erledigt_gefunden", tiere=_sh_text("anzahl_tiere", anzahl=st["gefunden"])))
            if s1[0] != "ok":
                s2 = ("warten", _sh_text("schild", "erst_schritt1"))
            elif n_offen:
                s2 = ("arbeit", _sh_text("schild", "n_offen", anzahl=n_offen))
            else:
                s2 = ("ok", _sh_text("schild", "nichts_offen"))
            zustaende = {"suchen": s1, "zuordnen": s2}
            if s1[0] == "offen":
                text = _sh_text("status", "nicht_durchsucht", anzahl=z(nd), fotos=_sh_text("anzahl_fotos", anzahl=dateien))
                art, weiter, aktion = "fehler", _sh_text("status", "weiter1"), self.tiere_suchen
            elif s1[0] == "warten":
                text = (_sh_text("status", "ordner_nicht_gefunden") if not st["ordner"]
                        else _sh_text("status", "keine_fotos"))
                art, weiter, aktion = ("fehler" if not st["ordner"] else "ok"), "", None
            else:
                bekannt = (_sh_text("status", "bekannt", tiere=_sh_text("anzahl_tiere", anzahl=st["namen"])) if st["namen"]
                           else _sh_text("status", "kein_tier"))
                text = (_sh_text("status", "ok", text=bekannt)
                        + (_sh_text("status", "offen_zusatz", tiere=_sh_text("anzahl_tiere", anzahl=n_offen),
                              fotos=_sh_text("anzahl_fotos", anzahl=f_offen)) if n_offen
                           else _sh_text("status", "nichts_offen_zusatz")))
                art = "ok"
                weiter, aktion = (_sh_text("status", "jetzt_zuordnen"), self.tiere_oeffnen) if n_offen else ("", None)
        self.setze_nav_zahl("haustiere", n_offen if st.get("verfuegbar", True) else 0,      # Schritt 308: ✓ wenn erledigt
                            erledigt=st.get("verfuegbar", True) and all(z[0] == "ok" for z in zustaende.values()))
        naechster = next((k for k in ("suchen", "zuordnen") if zustaende[k][0] in ("offen", "arbeit")), None)
        farben = {"ok": (S.GRUEN, S.GRUEN_HELL), "offen": (S.ROT, S.ROT_HELL), "arbeit": (S.AKZENT, "white"),
                  "warten": (S.HELLGRAU, None)}
        for k, (f, kopf, l_nr, schild, l_text, knopf) in self.ts_karten.items():
            zustand, schildtext = zustaende[k]
            ist_naechster = k == naechster
            hg = S.AKZENT_HELL if ist_naechster else S.KPI_GRUND
            f.configure(bg=hg, highlightthickness=2 if ist_naechster else 1,
                        highlightbackground=S.AKZENT if ist_naechster else S.RAND)
            for w in (kopf, l_text):
                w.configure(bg=hg)
            l_nr.configure(bg=hg, fg=S.AKZENT if ist_naechster else "#7f8aa0")
            fg, bg = farben[zustand]
            schild.configure(text=schildtext, fg=fg, bg=bg or hg)
            knopf.farbe("primaer" if ist_naechster else "sekundaer")
            knopf.sperren(zustand == "warten")
        fg, bg = {"ok": (S.GRUEN, S.GRUEN_HELL), "fehler": (S.ROT, S.ROT_HELL)}[art]
        for w in (self.ts_status_zeile, self.tiere_status, self.ts_weiter):
            w.configure(bg=bg)
        self.tiere_status.configure(text=text, fg=fg, wraplength=S.px(820))
        self.ts_weiter.configure(text=weiter)
        self._ts_weiter_aktion = aktion
        if getattr(self, "_erkennen_gesperrt", False):           # Schritt 542
            self.erkennen_sperren(True)
