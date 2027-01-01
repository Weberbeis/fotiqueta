"""Fotiqueta: Reiter „Gesichter“ (Namen lernen, Gesichter suchen).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import time
import threading
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung
import ft_gesichter                    # Gesichtserkennung (Schritt 71): Fenster „Gesichter“, Reiter „Gesichter“
import ft_sprache                      # Schritt 216: Anzeigetexte aus sprachen\<kürzel>\seite_gesichter.json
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
import gui_gesichter
import gui_stil


def _sg_text(*pfad, **werte):
    """Schritt 216 (Regel 8): Texte der Seite „Gesichter“."""
    return ft_sprache.text("seite_gesichter", *pfad, **werte)


class SeiteGesichter:
    """Reiter „Gesichter“ (Namen lernen, Gesichter suchen) - Teil des Hauptfensters (App erbt davon)."""

    def baue_reiter_gesichter(self, seite, werte):
        """Schritt 71: Gesichtserkennung - Lernen, Suchen, Fenster, Anzeige-Einstellungen, Datenschutz."""
        # Schritt 155 (Umbau 3c, Prototyp): „In drei Schritten“ mit Stand je Schritt - der nächste offene Schritt ist blau
        # umrahmt (Nutzer 27.11.2026: „Wie komme ich am schnellsten zu „Gesichter zuordnen“?“), offene Schritte rot
        S = gui_stil
        g = self.gruppe(seite, _sg_text("gruppe_schritte"), 0, "voll")
        ttk.Label(g, text=_sg_text("erklaerung"), foreground=S.GRAU).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.feld(g, "FOTO_BIBLIOTHEK", 1, werte, beschriftung=gui_einstellungen.BESCHRIFTUNG["FOTO_BIBLIOTHEK"] + ":")
        self.gs_schritte = tk.Frame(g, bg=S.KARTE)
        self.gs_schritte.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(S.px(8), 0))
        self.gs_karten = {}
        for i, (schl, nr, befehl) in enumerate((("lernen", "1", self.gesichter_lernen),
                                                ("suchen", "2", self.gesichter_suchen),
                                                ("zuordnen", "3", self.gesichter_oeffnen))):
            titel, text, hilfe = (_sg_text("schritte", schl, "titel"), _sg_text("schritte", schl, "text"),
                                  _sg_text("schritte", schl, "hilfe"))
            self.gs_schritte.columnconfigure(i, weight=1, uniform="schritt")
            f = tk.Frame(self.gs_schritte, bg=S.KPI_GRUND, highlightthickness=1, highlightbackground=S.RAND)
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
            self.gs_karten[schl] = (f, kopf, l_nr, schild, l_text, knopf)
        self.gs_status_zeile = tk.Frame(g, bg=S.KPI_GRUND)
        self.gs_status_zeile.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(S.px(10), 0))
        self.gesichter_status = tk.Label(self.gs_status_zeile, text="", font=(S.SCHRIFT, 9), fg=S.GRAU,
                                         bg=S.KPI_GRUND, padx=10, pady=6, justify="left", anchor="w")
        # Nutzer 27.11.2026 („Kannst du Fehler sehen?“): der Link stand ganz rechts, weit weg vom Satz - jetzt direkt
        # hinter dem Text (wie der Link unter „KI & Kontext“)
        self.gesichter_status.pack(side="left")
        self.gs_weiter = tk.Label(self.gs_status_zeile, text="", font=(S.SCHRIFT, 9, "bold", "underline"), fg=S.AKZENT,
                                  bg=S.KPI_GRUND, cursor="hand2", padx=4)
        self.gs_weiter.pack(side="left")
        self.gs_weiter.bind("<Button-1>", lambda e: getattr(self, "_gs_weiter_aktion", None) and self._gs_weiter_aktion())
        # Schritt 109: eigener Stopp-Knopf (nur während Lernen/Suchen bedienbar)
        # Schritt 486 (Nutzer 19.12.2026: „Gesichter Suchen?“): links „❚❚ Pause“ (nur beim Suchen und Lernen), rechts Stopp
        lk = ttk.Frame(g)
        lk.grid(row=4, column=0, columnspan=3, sticky="w", pady=(S.px(8), 0))
        self.gesichter_pause_knopf = self.pause_knopf_bauen(lk)
        self.gesichter_stopp_knopf = ttk.Button(lk, text=_sg_text("stopp", "text"), style="Stopp.TButton",
                                                command=self.stoppen, state="disabled")
        self.gesichter_stopp_knopf.pack(side="left")
        # Nutzer 27.11.2026 („wo war der Designer?“): ein dauerhaft grauer Klotz wirkt kaputt - der Knopf erscheint nur,
        # solange gelernt oder gesucht wird (dann rot), sonst ist er weg (_gesichter_stopp)
        lk.grid_remove()
        gui_dialoge.Hinweis(self.gesichter_stopp_knopf, _sg_text("stopp", "hinweis"))

        # Stand neu, sobald Foto-Bibliothek bzw. Bilderordner (Schritt 162: Zahl-Schild) geändert sind
        for k in ("FOTO_BIBLIOTHEK", "BILD_ORDNER"):
            if k in self.vars:
                self.vars[k].trace_add("write", lambda *_, k=k: self._gs_feld_geaendert(k))

        g = self.gruppe(seite, _sg_text("gruppe_taggen"), 1, 0)
        hz = ttk.Frame(g)
        hz.grid(row=0, column=0, columnspan=3, sticky="w", pady=1)
        self.kurzfeld(hz, "GESICHTER_IM_LAUF", werte)
        vz = ttk.Frame(g)                                  # Schritt 135: „… auch im Vergleichsmodus“
        vz.grid(row=1, column=0, columnspan=3, sticky="w", pady=1)
        im_vergleich = self.kurzfeld(vz, "GESICHTER_IM_VERGLEICH", werte)

        def vergleich_freigeben(*_):
            try:
                im_vergleich.configure(state="normal" if self.vars["GESICHTER_IM_LAUF"].get() else "disabled")
            except tk.TclError:
                pass
        self.vars["GESICHTER_IM_LAUF"].trace_add("write", vergleich_freigeben)
        vergleich_freigeben()

        g = self.gruppe(seite, _sg_text("gruppe_anzeige"), 1, 1)
        self.feld(g, "GESICHT_MIN_PX", 0, werte, beschriftung=gui_einstellungen.BESCHRIFTUNG["GESICHT_MIN_PX"] + ":")
        self.feld(g, "GESICHT_MIN_SCHAERFE", 1, werte, beschriftung=gui_einstellungen.BESCHRIFTUNG["GESICHT_MIN_SCHAERFE"] + ":")
        # Schritt 152: moderne Regler (gui_stil.regler); die linken Wörter rechtsbündig in gleicher Breite, damit beide
        # Regler an derselben Stelle beginnen (Nutzer 27.11.2026: „ausgerichtet … war gut erkannt“)
        paare = (("GESICHT_VORSCHLAEGE", _sg_text("regler", "vorsichtig"), _sg_text("regler", "grosszuegig")),
                 ("GESICHT_GRUPPIERUNG", _sg_text("regler", "streng"), _sg_text("regler", "locker")))
        breite_links = max(len(p[1]) for p in paare)
        self.gesichter_regler = {}
        for z, (k, links, rechts) in enumerate(paare, 2):
            ttk.Label(g, text=gui_einstellungen.BESCHRIFTUNG[k] + ":").grid(row=z, column=0, sticky="w", pady=3)
            zz = ttk.Frame(g)
            zz.grid(row=z, column=1, columnspan=2, sticky="w", padx=(6, 0))
            self.vars[k] = tk.IntVar(value=int(werte[k] or 0))
            ttk.Label(zz, text=links, width=breite_links, anchor="e", foreground=gui_stil.GRAU).pack(side="left")
            s = gui_stil.regler(zz, self.vars[k], hinweis=next(f[3] for f in gui_einstellungen.FELDER if f[0] == k))
            s.pack(side="left", padx=8)
            ttk.Label(zz, text=rechts, foreground=gui_stil.GRAU).pack(side="left")
            self.gesichter_regler[k] = s

        def standard():
            for k in ("GESICHT_MIN_PX", "GESICHT_MIN_SCHAERFE", "GESICHT_VORSCHLAEGE", "GESICHT_GRUPPIERUNG"):
                self.vars[k].set(gui_einstellungen.STANDARD[k] if k.startswith("GESICHT_MIN") else int(gui_einstellungen.STANDARD[k]))
        b = ttk.Button(g, text=_sg_text("standard"), command=standard)
        b.grid(row=4, column=0, sticky="w", pady=(6, 0))
        gui_dialoge.Hinweis(b, _sg_text("standard_hinweis"))

        g = self.gruppe(seite, _sg_text("gruppe_datenschutz"), 2, "voll")    # Doku-Runde 201: allgemeiner
        ttk.Label(g, text=_sg_text("datenschutz"),
                  wraplength=gui_stil.px(900), foreground=gui_stil.GRAU).grid(row=0, column=0, columnspan=3, sticky="w")
        b = self.gs_loeschen_knopf = ttk.Button(g, text=_sg_text("loeschen", "text"), command=self.gesichter_daten_loeschen)
        b.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 4))
        gui_dialoge.Hinweis(b, _sg_text("loeschen", "hinweis"))
        self.feld(g, "PERSONEN_ELTERNTAG", 2, werte, breite=14, beschriftung=gui_einstellungen.BESCHRIFTUNG["PERSONEN_ELTERNTAG"] + ":")
        self.root.after(500, self.gesichter_status_zeigen)

    # ---------- Gesichter (Schritt 71) ----------
    def _gesichter_vorbereiten(self, ordner_noetig=True):
        """Einstellungen übernehmen, ExifTool und Modelle prüfen. Gibt True zurück, wenn es losgehen kann."""
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _sg_text("lauf_laeuft"))
            return False
        werte = self.werte()
        fehler = gui_einstellungen.uebernehme_einstellungen(werte)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _sg_text("korrigieren", liste="\n- ".join(fehler)))
            return False
        gui_einstellungen.speichere_einstellungen(werte, self.einstellungs_pfad)
        ok, grund = ft_gesichter.verfuegbar()
        if not ok:
            messagebox.showerror(gui_einstellungen.TITEL, _sg_text("nicht_verfuegbar", grund=grund))
            return False
        pfad, info = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(gui_einstellungen.TITEL, _sg_text("exiftool", info=info))
            return False
        if ordner_noetig and not os.path.isdir(ft.BILD_ORDNER or ""):
            messagebox.showerror(gui_einstellungen.TITEL, _sg_text("kein_ordner", ordner=ft.BILD_ORDNER or _sg_text("leer")))
            return False
        return True

    def _gesichter_aufgabe(self, funktion, titel, nach_ende=None, pause=False):
        ft.ABBRUCH_ANGEFORDERT = False
        # Stand der drei Schritte frischt lauf_beendet nach JEDER Aufgabe auf (Schritt 169: kein zweites Auffrischen hier)
        self._starte_aufgabe(funktion, titel, nach_ende=nach_ende, ausgabe="gesichter")
        self.aufgabe_pausierbar = pause                        # Schritt 489
        self.stopp_knopf.configure(state="normal")             # Lernen/Suchen lässt sich anhalten
        self._gesichter_stopp("normal", pause=pause)           # Schritt 109: auch auf der Seite „Gesichter“ sichtbar

    def _gesichter_stopp(self, zustand, pause=False):
        """Schritt 486: Stopp und (nur beim Suchen/Lernen, pause=True) „❚❚ Pause“ links davon - nur während der Aufgabe."""
        knopf = getattr(self, "gesichter_stopp_knopf", None)
        if knopf is not None:
            try:
                knopf.configure(state=zustand)
                p = getattr(self, "gesichter_pause_knopf", None)
                if str(zustand) == "normal":
                    knopf.master.grid()                # nur während Lernen/Suchen sichtbar
                    if p is not None:
                        p.pack(side="left", padx=(0, gui_stil.px(8)), before=knopf) if pause else p.pack_forget()
                        self._pause_knoepfe_zeigen()
                else:
                    knopf.master.grid_remove()
            except tk.TclError:
                pass

    @staticmethod
    def gesichter_stand(ordner, bibliothek=None, abbruch=None):
        """Schritt 155: Stand der drei Schritte (ohne Fenster, auch im Hintergrund aufrufbar): Foto-Bibliothek
        angegeben, gelernt, Fotos im Bilderordner, davon noch nicht durchsucht, offene Gesichter (Gesichter, Fotos).
        Schritt 175: `abbruch()` wird zwischendurch gefragt - ist die Anfrage überholt (anderer Ordner, neue
        Eingabe), endet die Ermittlung sofort mit None (vorher lief z. B. ein Durchsuchen von „C:\\“ bis zum Ende)."""
        abbruch = abbruch or (lambda: False)
        st = {"verfuegbar": True, "grund": "", "gelernt": 0, "personen": 0, "ordner": bool(ordner and
              os.path.isdir(ordner)), "dateien": 0, "nicht_durchsucht": 0, "offen": (0, 0),
              "bibliothek": bool(bibliothek and os.path.isdir(bibliothek))}
        ok, grund = ft_gesichter.verfuegbar()
        if not ok:
            st.update(verfuegbar=False, grund=grund)
            return st
        try:
            s = ft_gesichter.lade_sammlung()
            st["gelernt"], st["personen"] = len(s["name"]), len(set(s["name"]))
        except Exception as e:
            st["grund"] = _sg_text("lernsammlung_fehler", fehler=e)
        if st["ordner"]:
            dateien = ft_gesichter.bilder_unter(ordner, abbruch)   # externe Prüfung 15.12.2026
            if dateien is None:
                return None
            st["dateien"] = len(dateien)
            if not ft_gesichter.hat_daten(ordner):           # Schritt 169: noch nie durchsucht - nichts anlegen
                st["nicht_durchsucht"] = len(dateien)
                return st
            od = ft_gesichter.OrdnerDaten(ordner)
            st["nicht_durchsucht"] = sum(1 for p in dateien if od.braucht_suche(p))
            if abbruch():
                return None
            if st["dateien"] > st["nicht_durchsucht"]:
                try:
                    st["offen"] = tuple(ft_gesichter.Vorschlaege(od).offen_zahl())
                except Exception:
                    pass
        return st

    def _gs_pfad(self, k):
        """Schritt 169: Pfad wie bei Läufen gelesen (Anführungszeichen aus „Als Pfad kopieren“, ~, relativ) - sonst
        zeigte die Seite „Bilderordner fehlt“, obwohl Taggen und Suchen mit demselben Ordner gingen."""
        text = self.vars[k].get() if k in self.vars else ""
        try:
            return gui_einstellungen.einlesen(k, "pfad", text.strip())
        except ValueError:
            return text.strip()

    def _gs_feld_geaendert(self, k):
        """Foto-Bibliothek oder Bilderordner geändert -> Stand neu, nach einer kurzen Pause beim Tippen. Schritt 175:
        statt auf das Verlassen des Felds zu warten (ein Klick auf die eigenen Knöpfe verlässt es nicht - „Namen
        lernen“ blieb gesperrt) - ein halber Pfad wie „C:\\“ ist harmlos, weil jede neue Eingabe die laufende
        Ermittlung abbricht."""
        if getattr(self, "_gs_warten", None):
            self.root.after_cancel(self._gs_warten)
        self._gs_warten = self.root.after(700, self.gesichter_status_zeigen)

    def _gs_einstellungen_uebernehmen(self):
        """Schritt 169: Mindestbreite/-schärfe und die Regler wirken auf die Zahl offener Gesichter - beim Start ist
        noch nichts übernommen, das Zahl-Schild zählte sonst mit den Standardwerten."""
        for k in ("GESICHT_MIN_PX", "GESICHT_MIN_SCHAERFE", "GESICHT_VORSCHLAEGE", "GESICHT_GRUPPIERUNG"):
            if k in self.vars:
                try:
                    setattr(ft, k, gui_einstellungen.einlesen(k, "int", str(self.vars[k].get()).strip()))
                except (ValueError, tk.TclError):
                    pass

    GS_FRISCH_S = 2.0           # Schritt 175: gleiche Anfrage innerhalb dieser Zeit nach einer Ermittlung = nicht nochmal

    def gesichter_status_zeigen(self, erzwingen=False):
        """Stand im Hintergrund ermitteln (große Ordner dauern) und dann die drei Schritte zeigen.
        Schritt 163: nie während eines Laufs/einer Gesichter-Aufgabe (die schreibt gerade die Gesichter-Daten; das
        Laufende frischt danach auf). Schritt 169: außerhalb der Seite „Gesichter“ nur, wenn es Gesichter-Daten zu
        DIESEM Bilderordner gibt. Schritt 175: höchstens EINE Ermittlung zur Zeit - eine gleiche Anfrage (gleicher
        Ordner) wird übergangen, solange eine läuft oder gerade eine fertig wurde (Seitenwechsel, Programmstart);
        `erzwingen` (Daten haben sich geändert: Aufgabe zu Ende, Fenster zu, gelöscht, importiert) holt sie danach
        einmal nach; eine andere Anfrage bricht die laufende ab und rechnet neu."""
        if not hasattr(self, "gs_karten"):
            return
        if hasattr(self, "lauf") and self.lauf.laeuft():
            self._gs_nr = getattr(self, "_gs_nr", 0) + 1       # ein noch laufendes älteres Ergebnis gilt nicht mehr
            return
        ordner, bibliothek = self._gs_pfad("BILD_ORDNER"), self._gs_pfad("FOTO_BIBLIOTHEK")
        if getattr(self, "aktive_seite", None) != "gesichter" and not ft_gesichter.hat_daten(ordner):
            self._gs_nr = getattr(self, "_gs_nr", 0) + 1
            if hasattr(self, "setze_nav_zahl"):
                self.setze_nav_zahl("gesichter", 0)
            return
        eingabe = (ordner, bibliothek)
        t = getattr(self, "_gs_thread", None)
        if t is not None and t.is_alive():
            if eingabe == getattr(self, "_gs_eingabe", None) and not erzwingen:
                return                                        # dieselbe Ermittlung läuft schon
            if eingabe != getattr(self, "_gs_eingabe", None):
                self._gs_nr = getattr(self, "_gs_nr", 0) + 1   # andere Eingabe: laufende Ermittlung abbrechen
            self._gs_nochmal = True
            return
        if (not erzwingen and eingabe == getattr(self, "_gs_eingabe", None)
                and time.time() - getattr(self, "_gs_fertig_zeit", 0) < self.GS_FRISCH_S):
            return                                            # gerade eben ermittelt
        self._gs_nochmal = False
        self._gs_einstellungen_uebernehmen()
        self._gs_nr = getattr(self, "_gs_nr", 0) + 1
        self._gs_eingabe = eingabe
        nr, ergebnis = self._gs_nr, {}
        try:
            self.gesichter_status.configure(text=_sg_text("stand_ermittelt"), fg=gui_stil.GRAU)
        except tk.TclError:
            return

        def arbeit():
            try:
                ergebnis["st"] = self.gesichter_stand(ordner, bibliothek, abbruch=lambda: self._gs_nr != nr)
            except Exception as e:                                # nie das Fenster stören
                ergebnis["st"] = {"verfuegbar": False, "grund": str(e)}

        def abholen():
            if "st" not in ergebnis or th.is_alive():
                self.root.after(150, abholen)
                return
            self._gs_fertig_zeit = time.time()
            if getattr(self, "_gs_nochmal", False):               # inzwischen erneut angefordert: jetzt nachholen
                self._gs_nochmal = False
                self.gesichter_status_zeigen(erzwingen=True)
            elif nr == self._gs_nr and ergebnis["st"] is not None:   # nur das neueste, vollständige Ergebnis
                self.gesichter_schritte_zeigen(ergebnis["st"])
        th = self._gs_thread = threading.Thread(target=arbeit, daemon=True)
        th.start()
        self.root.after(150, abholen)

    def gesichter_schritte_zeigen(self, st):
        """Die drei Schritte je nach Stand (Prototyp): erledigt grün, offen rot, Schritt 3 „N offen“ blau (Arbeit,
        kein Fehler); der nächste offene Schritt blau umrahmt mit blauem Knopf; Statuszeile mit „Weiter …“."""
        S, z = gui_stil, ft_zahlen.zahl
        self._gs_stand = st
        if not st.get("verfuegbar", True):
            zustaende = {k: ("warten", "–") for k in ("lernen", "suchen", "zuordnen")}
            text, art, weiter, aktion = _sg_text("status", "nicht_verfuegbar", grund=st.get("grund", "")), "fehler", "", None
        else:
            gelernt, nd, dateien = st["gelernt"], st["nicht_durchsucht"], st["dateien"]
            n_offen, f_offen = st["offen"]
            # Nutzer 27.11.2026: streng aufeinander - ohne Foto-Bibliothek kein Schritt 1, ohne Schritt 1 keine Zahl
            # in Schritt 2 (gelernt zählt auch ohne Bibliothek: früher gelernte Namen bleiben gültig)
            if gelernt:
                s1 = ("ok", _sg_text("schild", "erledigt_gelernt", gesichter=_sg_text("anzahl_gesichter", anzahl=gelernt)))
            elif not st.get("bibliothek", True):
                s1 = ("warten", _sg_text("schild", "erst_bibliothek"))
            else:
                s1 = ("offen", _sg_text("schild", "nie_gelernt"))
            if s1[0] != "ok":
                s2 = ("warten", _sg_text("schild", "erst_schritt1"))
            elif not st["ordner"]:
                s2 = ("warten", _sg_text("schild", "ordner_fehlt"))
            elif not dateien:
                s2 = ("warten", _sg_text("schild", "keine_fotos"))
            elif nd:
                s2 = ("offen", _sg_text("schild", "offen_fotos", anzahl=z(nd), fotos=_sg_text("anzahl_fotos", anzahl=dateien)))
            else:
                s2 = ("ok", _sg_text("schild", "erledigt"))
            if s2[0] != "ok":
                s3 = ("warten", _sg_text("schild", "erst_schritt2"))
            elif n_offen:
                s3 = ("arbeit", _sg_text("schild", "n_offen", anzahl=n_offen))
            else:
                s3 = ("ok", _sg_text("schild", "nichts_offen"))
            zustaende = {"lernen": s1, "suchen": s2, "zuordnen": s3}
            if s1[0] == "warten":
                text = _sg_text("status", "bibliothek_fehlt")
                art, weiter = "fehler", _sg_text("status", "bibliothek_waehlen")

                def aktion():
                    self._ordner_waehlen("FOTO_BIBLIOTHEK", _sg_text("status", "bibliothek_titel"))
                    self.gesichter_status_zeigen(erzwingen=True)
            elif s1[0] == "offen":
                text, art = _sg_text("status", "nichts_gelernt"), "fehler"
                weiter, aktion = _sg_text("status", "weiter1"), self.gesichter_lernen
            elif s2[0] == "offen":
                text = _sg_text("status", "nicht_durchsucht", anzahl=z(nd), fotos=_sg_text("anzahl_fotos", anzahl=dateien))
                art, weiter, aktion = "fehler", _sg_text("status", "weiter2"), self.gesichter_suchen
            elif s2[0] == "warten":                            # Schritt 169: nicht grün „nichts offen“
                text = (_sg_text("status", "ordner_nicht_gefunden") if not st["ordner"]
                        else _sg_text("status", "keine_fotos"))
                art, weiter, aktion = ("fehler" if not st["ordner"] else "ok"), "", None
            else:
                text = (_sg_text("status", "gelernt", gesichter=_sg_text("anzahl_gesichter", anzahl=gelernt),
                           personen=_sg_text("anzahl_personen", anzahl=st["personen"]))
                        + (_sg_text("status", "offen_zusatz", gesichter=_sg_text("anzahl_gesichter", anzahl=n_offen),
                              fotos=_sg_text("anzahl_fotos", anzahl=f_offen)) if n_offen
                           else _sg_text("status", "nichts_offen_zusatz")))
                art = "ok"
                weiter, aktion = (_sg_text("status", "jetzt_zuordnen"), self.gesichter_oeffnen) if n_offen else ("", None)
            if hasattr(self, "setze_nav_zahl"):                  # Schritt 308: alles erledigt -> ✓ im Workflow
                self.setze_nav_zahl("gesichter", n_offen, erledigt=all(z[0] == "ok" for z in (s1, s2, s3)))
        naechster = next((k for k in ("lernen", "suchen", "zuordnen") if zustaende[k][0] in ("offen", "arbeit")), None)
        farben = {"ok": (S.GRUEN, S.GRUEN_HELL), "offen": (S.ROT, S.ROT_HELL), "arbeit": (S.AKZENT, "white"),
                  "warten": (S.HELLGRAU, None)}
        for k, (f, kopf, l_nr, schild, l_text, knopf) in self.gs_karten.items():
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
        for w in (self.gs_status_zeile, self.gesichter_status, self.gs_weiter):
            w.configure(bg=bg)
        self.gesichter_status.configure(text=text, fg=fg, wraplength=S.px(820))
        self.gs_weiter.configure(text=weiter)
        self._gs_weiter_aktion = aktion
        if getattr(self, "_erkennen_gesperrt", False):           # Schritt 542: Ergebnis kam erst nach dem Start an
            self.erkennen_sperren(True)

    def erkennen_sperren(self, gesperrt):
        """Schritt 542 (Nutzer 30.12.2026: „‚Tiere suchen‘ ist aktiv, obwohl das gar nicht möglich wäre. Da ‚Gesichter suchen‘
        läuft“): solange ein Lauf oder eine Aufgabe arbeitet, sind die Knöpfe der Seiten „Gesichter“ und „Haustiere“ grau
        (Regel 9). Die Zahlen verschwinden so lange - sie konnten noch vom vorigen Bilderordner stammen. Danach steht der letzte
        Stand wieder da, bis lauf_beendet ihn neu ermittelt hat."""
        self._erkennen_gesperrt = gesperrt
        S = gui_stil
        for karten, zeile, status, weiter, stand, zeigen, knoepfe in (
                ("gs_karten", "gs_status_zeile", "gesichter_status", "gs_weiter", "_gs_stand", self.gesichter_schritte_zeigen,
                 ("gs_loeschen_knopf",)),
                ("ts_karten", "ts_status_zeile", "tiere_status", "ts_weiter", "_ts_stand", self.tiere_schritte_zeigen,
                 ("ts_lernen_knopf", "ts_loeschen_knopf"))):
            if not hasattr(self, karten):
                continue
            try:
                for n in knoepfe:
                    if hasattr(self, n):
                        getattr(self, n).configure(state="disabled" if gesperrt else "normal")
                if not gesperrt:
                    if getattr(self, stand, None):
                        zeigen(getattr(self, stand))
                    else:                                        # noch nie ermittelt
                        for k in getattr(self, karten).values():
                            k[5].sperren(False)
                        getattr(self, status).configure(text="")
                    continue
                for f, kopf, l_nr, schild, l_text, knopf in getattr(self, karten).values():
                    f.configure(bg=S.KPI_GRUND, highlightthickness=1, highlightbackground=S.RAND)
                    for w in (kopf, l_text):
                        w.configure(bg=S.KPI_GRUND)
                    l_nr.configure(bg=S.KPI_GRUND, fg="#7f8aa0")
                    schild.configure(text="", bg=S.KPI_GRUND)
                    knopf.farbe("sekundaer")
                    knopf.sperren(True)
                for w in (zeile, status, weiter):
                    getattr(self, w).configure(bg=S.KPI_GRUND)
                getattr(self, status).configure(text=_sg_text("status", "gesperrt"), fg=S.GRAU)
                getattr(self, weiter).configure(text="")
                setattr(self, "_gs_weiter_aktion" if weiter == "gs_weiter" else "_ts_weiter_aktion", None)
            except tk.TclError:
                pass

    def gesichter_lernen(self):
        if not self._gesichter_vorbereiten(ordner_noetig=False):
            return
        bib = ft.FOTO_BIBLIOTHEK
        if not bib or not os.path.isdir(bib):
            messagebox.showerror(gui_einstellungen.TITEL, _sg_text("bibliothek_noetig"))
            return

        def arbeit():
            gelesen, zu_lernen, gesamt, personen = ft_gesichter.lerne_bibliothek(
                bib, abbruch=lambda: ft.ABBRUCH_ANGEFORDERT)
            ft_ausgabe.zeile(gui_texte.ergebnis_zeile(gui_texte.lern_ergebnis(gelesen, zu_lernen, gesamt, personen)),
                             art="ergebnis", fehler=0)                 # Schritt 211: Kennung
        self._gesichter_aufgabe(arbeit, _sg_text("aufgabe_lernen"), pause=True)

    def gesichter_suchen(self, danach_oeffnen=True):
        if not self._gesichter_vorbereiten():
            return
        ordner = ft.BILD_ORDNER

        def arbeit():
            od = ft_gesichter.OrdnerDaten(ordner)
            n = od.suche(abbruch=lambda: ft.ABBRUCH_ANGEFORDERT)
            ft_ausgabe.zeile(_sg_text("ergebnis_suchen", fotos=_sg_text("anzahl_fotos", anzahl=n),
                                    gesichter=_sg_text("anzahl_gesichter", anzahl=len(od.g))), art="ergebnis", fehler=0)
        self._gesichter_aufgabe(arbeit, _sg_text("aufgabe_suchen"),
                                nach_ende=(lambda: self.gesichter_oeffnen(suchen=False)) if danach_oeffnen else None,
                                pause=True)

    def gesichter_oeffnen(self, suchen=True):
        """Fenster „Gesichter“ für den Bilderordner; noch nicht untersuchte Fotos werden vorher gesucht."""
        if not self._gesichter_vorbereiten():
            return None
        if not len(ft_gesichter.lade_sammlung()["name"]) and not messagebox.askyesno(
                gui_einstellungen.TITEL, _sg_text("ohne_namen")):
            return None
        od = ft_gesichter.OrdnerDaten(ft.BILD_ORDNER)
        dateien = ft_gesichter.bilder_unter(ft.BILD_ORDNER)     # externe Prüfung 15.12.2026
        offen = [p for p in dateien if od.braucht_suche(p)] if suchen else []
        if offen:
            # Schritt 128: vorher fragen - der Knopf „Gesichter“ startete still eine Suche (Nutzer: „Ich hätte erwartet,
            # dass sich die Gesichterverwaltung öffnet. Nein, es startet ein Scan..?“)
            # Schritt 285: beschriftete Knöpfe statt Ja/Nein/Abbrechen
            kopf, teile, ja, nein = gui_texte.suche_frage_teile("gesichter", gui_texte.gesichter_suche_frage(len(offen), len(dateien)))
            wahl = gui_dialoge.dreifach_frage(self.root, kopf, teile, ja, nein)
            if wahl is None:
                return None
            if wahl:
                self.gesichter_suchen()                        # öffnet danach selbst
                return None
        f = self.gesichter_fenster
        if f and f.fenster.winfo_exists():
            f.neu_laden(od)                                    # Schritt 199: auch nach Wechsel des Bilderordners
            gui_dialoge.werkzeug_vorne(f.fenster)               # Schritt 443
            return f
        self.gesichter_fenster = gui_gesichter.GesichterFenster(self, od)
        return self.gesichter_fenster

    def gesichter_daten_loeschen(self):
        if self.lauf.laeuft():                  # Schritt 169: ein laufendes Lernen schriebe die Sammlung danach neu
            messagebox.showwarning(gui_einstellungen.TITEL, _sg_text("aufgabe_laeuft"))
            return
        if not messagebox.askyesno(gui_einstellungen.TITEL, _sg_text("loeschen_frage"),
                                   icon="warning"):
            return
        f = self.gesichter_fenster
        if f and f.fenster.winfo_exists():
            f.fenster.destroy()
        n, uebrig = ft_gesichter.loesche_lernsammlung()
        # Schritt 175 (Datenschutz): auch automatische Sicherungen vor einem Import, die Gesichter-Daten enthalten
        for p in gui_einstellungen.vor_import_mit_gesichtern(self.einstellungs_pfad):
            try:
                os.remove(p)
                n += 1
            except OSError:
                uebrig.append(p)
        if uebrig:
            messagebox.showwarning(gui_einstellungen.TITEL, _sg_text("nicht_geloescht", anzahl=len(uebrig),
                                                              dateien=_sg_text("anzahl_dateien", anzahl=n),
                                                              ordner=ft_gesichter.daten_ordner()))
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _sg_text("geloescht", dateien=_sg_text("anzahl_dateien", anzahl=n)))
        self.gesichter_status_zeigen(erzwingen=True)
