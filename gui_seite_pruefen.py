"""Fotiqueta: Seite „Ordner prüfen“ unter ORDNUNG (Schritt 430).

Nutzer 17.12.2026: kein Foto hatte GPS - gemerkt erst beim Taggen. „… VOR dem Lauf auslesen und eine Empfehlung abgeben,
was man vor dem Lauf machen sollte“, als erster Eintrag unter ORDNUNG; „im rechten Fenster das auch erklären was da
passiert. Und natürlich einen Button zum Starten“. Oben die Erklärung mit „Prüfung starten“, darunter das Ergebnis: eine
Empfehlung und je Punkt eine Zeile mit Ampelpunkt und dem passenden Knopf. Die Logik steht in ft_pruefung.

Teil des Hauptfensters (App erbt SeitePruefen) - Namen eindeutig (test_v71).
"""
import os
import time
import Fotiqueta_kern as ft
import ft_ausgabe
import ft_exiftool
import ft_nacharbeiten
import ft_pruefung
import ft_sprache
import ft_zahlen
try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:                       # Tests ohne Oberfläche
    tk = messagebox = None
import gui_einstellungen
import gui_stil
import gui_system
import gui_texte


def _sp_text(*pfad, **werte):
    """Texte der Seite „Ordner prüfen“ (sprachen\\<kürzel>\\seite_pruefen.json)."""
    return ft_sprache.text("seite_pruefen", *pfad, **werte)


class SeitePruefen:
    """Seite „Ordner prüfen“ des Hauptfensters (Schritt 430)."""

    def baue_seite_pruefen(self, seite):
        S = gui_stil
        self.pruefung_ergebnis = None
        k = gui_stil.karte(seite, _sp_text("was", "titel"), untertitel=_sp_text("was", "untertitel"))
        k.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, S.px(12)))
        # nach der Prüfung macht die Erklärung dem Ergebnis Platz (dessen Zeilen sagen dasselbe mit Zahlen)
        self.pruefung_erklaerung = tk.Frame(k.innen, bg=S.KARTE)
        self.pruefung_erklaerung.pack(fill="x")
        for nr in (1, 2, 3, 4):
            z = tk.Frame(self.pruefung_erklaerung, bg=S.KARTE)
            z.pack(fill="x", pady=(0, S.px(3)))
            tk.Label(z, text="•", font=(S.SCHRIFT, 9, "bold"), fg=S.GRAU, bg=S.KARTE, width=2, anchor="e").pack(
                side="left", anchor="n", padx=(0, S.px(8)))
            tk.Label(z, text=_sp_text("was", f"punkt{nr}"), font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE,
                     justify="left", anchor="w", wraplength=S.px(720)).pack(side="left", fill="x")
        self.pruefung_reihe = tk.Frame(k.innen, bg=S.KARTE)
        self.pruefung_reihe.pack(anchor="w", pady=(S.px(8), 0))
        self.pruefung_start_knopf = self.pruefung_stopp_knopf = None
        k2 = gui_stil.karte(seite, _sp_text("ergebnis", "titel"))
        k2.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, S.px(12)))
        self.pruefung_rahmen = tk.Frame(k2.innen, bg=S.KARTE)
        self.pruefung_rahmen.pack(fill="x")
        self.pruefung_zeigen()

    # ---------- Prüfen
    def _pruefung_vorbereiten(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _sp_text("fehler", "laeuft"))
            return None
        werte = self.werte()
        # wie beim Tag-Editor: nur prüfen, was gebraucht wird - ungültige KI-Einstellungen stören hier nicht
        fehler = gui_einstellungen.uebernehme_einstellungen(werte, pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _sp_text("fehler", "korrigieren") + "\n\n- " + "\n- ".join(fehler))
            return None
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(gui_einstellungen.TITEL, _sp_text("fehler", "ordner", ordner=ordner or "–"))
            return None
        pfad, info = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(gui_einstellungen.TITEL, _sp_text("fehler", "exiftool", info=info))
            return None
        return ordner

    def pruefung_starten(self):
        ordner = self._pruefung_vorbereiten()
        if not ordner:
            return
        ft.ABBRUCH_ANGEFORDERT = False
        ergebnis = {}

        def arbeit():
            try:
                e = ft_pruefung.ordner_pruefen(ordner, namen_zaehlen=gui_texte.bereinigen_zahlen,
                                               nur_angaben=ft.nur_ordner_angaben_im_foto,
                                               abbruch=self._pruefung_abbruch_oder_warten)
            except ft_exiftool.ExifToolAbgebrochen:
                ft_ausgabe.zeile(_sp_text("gestoppt"), stufe="warnung")
                return
            ergebnis["wert"] = e
            punkte = ft_pruefung.pruefung_punkte(e)
            for p in punkte:
                ft_ausgabe.zeile(("–  " if p["stufe"] == "offen" else "✓  " if p["stufe"] == "ok" else "•  ") + p["titel"],
                                 stufe={"offen": "warnung", "ok": "ok"}.get(p["stufe"], "info"))
            for paare in (e["gleich"], e["aehnlich"]):
                for a, b in paare[:200]:
                    print(f"     {os.path.relpath(a, ordner)}  =  {os.path.relpath(b, ordner)}")
            for o, n in e["ohne_ort_ordner"][:200] if len(e["ohne_ort_ordner"]) > 1 else ():
                print(f"     {_sp_text('dieser') if o == '.' else o}: {ft_zahlen.zahl(n)}")
            ft_ausgabe.zeile(ft_pruefung.pruefung_empfehlung(punkte)[0]
                             if e["fotos"] or any(p["stufe"] == "offen" for p in punkte) else punkte[0]["titel"], art="ergebnis",
                             fehler=0)

        def danach():
            if "wert" in ergebnis:
                e = dict(ergebnis["wert"], zeit=time.strftime("%H:%M"), datum=time.strftime("%Y-%m-%d"))
                try:                                     # Schritt 529: Listen und Ergebnis gleich merken
                    e = ft_pruefung.pruefung_abschliessen(e)
                except OSError as ex:
                    ft_ausgabe.zeile(_sp_text("fehler", "merken", fehler=ex), stufe="warnung")
            else:
                e = {"abgebrochen": True}
            self.pruefung_ergebnis = e
            self.pruefung_zeigen()
            if e.get("uebernommen") and hasattr(self, "_ablauf_merken"):       # dort steht nicht mehr „Noch nicht gesucht“
                self._ablauf_merken("duplikate", ft_pruefung.pruefung_duplikate_uebernehmen(e)[1], weiter=False, ordner=e["ordner"])
            if hasattr(self, "uebrig_zeigen"):
                self.uebrig_zeigen()                     # Zahl bei „Ordner bereinigen“ passt sofort dazu
            self.pruefung_ordner_neu()                   # Schritt 441: Bilderordner während der Prüfung gewechselt
            # Das Ergebnis steht oben - das Protokoll geht zu (und von selbst wieder auf, wenn der Platz reicht)
            self.protokoll_durch_aufgabe.pop("pruefen", None)
            self.protokoll_manuell.discard("pruefen")
            self.protokoll_ergebnis.pop("pruefen", None)
            self.protokoll_umschalten("pruefen", False, manuell=False)
            self.root.after(150, lambda: self._werkzeug_platz("pruefen"))
        self.pruefung_ergebnis = {"laeuft": True}
        self.pruefung_zeigen()
        self._starte_aufgabe(arbeit, _sp_text("lauf", "aufgabe"), nach_ende=danach, ausgabe="pruefen")
        self.aufgabe_pausierbar = True                         # Schritt 489
        self.stopp_knopf.configure(state="normal")

    def _pruefung_abbruch_oder_warten(self):
        """Schritt 483/484 (Nutzer 19.12.2026: „‚Pause‘ und weitermachen … das Dateisystem für andere Dinge freigeben“):
        wird zwischen zwei Dateien gefragt (Hintergrund-Thread). In der Pause (❚❚, LaufSteuerung.lauf_pausieren) wartet
        die Prüfung hier - keine Datei ist offen, nichts wird gelesen -, bis „▶ Fortsetzen“ oder „■ Stoppen“ kommt.
        ft_pruefung rechnet die Wartezeit aus der Restzeit."""
        while ft.LAUF_PAUSE and not ft.ABBRUCH_ANGEFORDERT:
            time.sleep(0.2)
        return ft.ABBRUCH_ANGEFORDERT

    def pruefung_veraltet(self, ordner_neu=False):
        """Etwas hat sich geändert (Aufgabe beendet, Ordner-Angaben gespeichert): Ergebnis stehen lassen, aber sagen, dass
        neu zu prüfen ist. Anderer Bilderordner: Ergebnis weg."""
        if getattr(self, "_pruefung_bleibt", False) and not ordner_neu:      # Schritt 530: nur Tags geleert
            self._pruefung_bleibt = False
            self.pruefung_abgleichen()
            return
        e = getattr(self, "pruefung_ergebnis", None)
        if not e or e.get("laeuft") or not hasattr(self, "pruefung_rahmen"):
            return
        if ordner_neu or "ordner" not in e:
            self.pruefung_ergebnis = None
            w = self.ausgaben["pruefen"]                 # das Protokoll gehörte zum anderen Ordner
            w.configure(state="normal")
            w.delete("1.0", "end")
            w.configure(state="disabled")
            self.status_je_ausgabe.pop("pruefen", None)
        elif e.get("veraltet"):
            return
        else:
            self.pruefung_ergebnis = dict(e, veraltet=True)
            self._pruefung_speichern()
        self.pruefung_zeigen()

    def _pruefung_speichern(self):
        if (self.pruefung_ergebnis or {}).get("datum"):
            try:
                ft_pruefung.pruefung_merken(self.pruefung_ergebnis)
            except OSError:
                pass                                     # gerade gesperrt - beim nächsten Mal

    def pruefung_abgleichen(self):
        """Schritt 529: in „Nacharbeiten“ gelöscht oder abgehakt - die Zahl der Doppelten nachführen, ohne neue Prüfung."""
        e = getattr(self, "pruefung_ergebnis", None)
        if not e or "ordner" not in e or not hasattr(self, "pruefung_rahmen"):
            return
        neu = ft_pruefung.pruefung_nachziehen(e)
        if neu is not e:
            self.pruefung_ergebnis = neu
            self._pruefung_speichern()
            self.pruefung_zeigen()

    def pruefung_ordner_neu(self):
        """Bilderordner geändert: ein Ergebnis für einen anderen Ordner verschwindet."""
        alt = (getattr(self, "pruefung_ergebnis", None) or {}).get("ordner")
        neu = self._ordner()
        if alt and os.path.normcase(os.path.abspath(neu or ".")) != os.path.normcase(os.path.abspath(alt)):
            self.pruefung_veraltet(ordner_neu=True)
        if not getattr(self, "pruefung_ergebnis", None) and neu and os.path.isdir(neu) and hasattr(self, "pruefung_rahmen"):
            self.pruefung_ergebnis = ft_pruefung.pruefung_gemerkt(neu)       # Schritt 529: vom letzten Mal
            if self.pruefung_ergebnis:
                self.pruefung_zeigen()

    def _pruefung_wann(self, e):
        """„Geprüft um 21:22“ - an einem anderen Tag mit Datum."""
        datum = e.get("datum") or ""
        fotos = _sp_text("ergebnis", "fotos", anzahl=e["fotos"])
        if not datum or datum == time.strftime("%Y-%m-%d"):
            return _sp_text("ergebnis", "geprueft", zeit=e["zeit"], fotos=fotos)
        return _sp_text("ergebnis", "geprueft_am", fotos=fotos,
                        zeit=ft_sprache.datum_zeit(*datum.split("-"), *e["zeit"].split(":")))

    # ---------- Anzeigen
    def _pruefung_start_zeigen(self, schl, art, laeuft=False):
        """Start- und Stopp-Knopf neu setzen. Schritt 484 (Nutzer 19.12.2026: „Start wird zu Pause, Pause wird zu Start
        und Stoppen ist immer rechts aktiv. und das überall“): links „▶ Prüfung starten“ → während der Prüfung
        „❚❚ Pause“ → in der Pause „▶ Fortsetzen“ (blau); rechts immer „■ Stoppen“, grau ohne Prüfung."""
        for w in self.pruefung_reihe.winfo_children():
            w.destroy()
        if not laeuft:
            self.pruefung_start_knopf = gui_stil.Knopf(self.pruefung_reihe, _sp_text("knoepfe", schl), self.pruefung_starten,
                                                       art=art)
        elif ft.LAUF_PAUSE:
            self.pruefung_start_knopf = gui_stil.Knopf(self.pruefung_reihe, _sp_text("knoepfe", "fortsetzen"),
                                                       self.lauf_fortsetzen, art="primaer")
        else:
            self.pruefung_start_knopf = gui_stil.Knopf(self.pruefung_reihe, _sp_text("knoepfe", "pause"), self.lauf_pausieren,
                                                       art="pause", hinweis=_sp_text("knoepfe", "pause_hinweis"))
        # Schritt 490: Pause mit gezeichnetem Symbol; Schritt 491: alle Zustände gleich breit, „■ Stoppen“ hüpft nicht
        texte = [_sp_text("knoepfe", t) for t in ("start", "nochmal", "pause", "fortsetzen")]
        k = self.pruefung_start_knopf
        gui_stil.knopf_fest(k, k.cget("text"), texte, gui_stil.pause_symbol() if laeuft and not ft.LAUF_PAUSE else None)
        stoppt = laeuft and bool(getattr(self.lauf, "stopp_gewuenscht", False))      # Schritt 492: wird gerade gestoppt
        if stoppt:
            k.sperren(True)
        self.pruefung_start_knopf.pack(side="left")
        self.pruefung_stopp_knopf = gui_stil.Knopf(self.pruefung_reihe, _sp_text("knoepfe", "stopp"), self.stoppen, art="stopp")
        self.pruefung_stopp_knopf.sperren(not laeuft or stoppt)
        self.pruefung_stopp_knopf.pack(side="left", padx=(gui_stil.px(10), 0))

    def pruefung_zeigen(self):
        S = gui_stil
        r, e = self.pruefung_rahmen, self.pruefung_ergebnis or {}
        laeuft = bool(e.get("laeuft"))
        for w in r.winfo_children():
            w.destroy()
        fertig = "ordner" in e
        if fertig:
            self.pruefung_erklaerung.pack_forget()
        elif not self.pruefung_erklaerung.winfo_manager():
            self.pruefung_erklaerung.pack(fill="x", before=self.pruefung_reihe)
        if not fertig:
            self._pruefung_start_zeigen("start", "primaer", laeuft)
            tk.Label(r, text=_sp_text("ergebnis", "laeuft" if laeuft else "abgebrochen" if e else "leer"),
                     font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(anchor="w")
            self.setze_nav_zahl("pruefen", 0)
            self.werkzeug_neu_messen("pruefen")          # Schritt 469: Höhe des Inhalts hat sich geändert
            return
        punkte = ft_pruefung.pruefung_punkte(e, ohne_ki=self.ki_aus())
        text, art = ft_pruefung.pruefung_empfehlung(punkte)
        veraltet = bool(e.get("veraltet"))
        offen = sum(p["stufe"] == "offen" for p in punkte)
        # Schritt 529 (Nutzer 28.12.2026: „es stimmt trotzdem nicht überein“): „4“ zählte Aufgaben, „163“ daneben Dateien -
        # hier steht jetzt „!“ mit den offenen Punkten als Hinweis
        self.setze_nav_zahl("pruefen", 0, erledigt=not veraltet and not offen and bool(e["fotos"]),
                            offen="" if veraltet else "\n".join(p["titel"] for p in punkte if p["stufe"] == "offen"))
        # blau ist immer nur der nächste Schritt (Regel: Schritt 338)
        naechster = None if veraltet else next((p["schl"] for p in punkte if p["stufe"] == "offen" and p["aktion"]), None) or \
            next((p["schl"] for p in punkte if p["schl"] == "tags" and p["aktion"]), None)
        self._pruefung_start_zeigen("nochmal", "primaer" if veraltet or not naechster else "sekundaer")
        tk.Label(r, text=self._pruefung_wann(e) + ("\n" + _sp_text("ergebnis", "nachgezogen") if e.get("nachgezogen")
                                                   and not veraltet else ""), justify="left",
                 font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(anchor="w", pady=(0, S.px(6)))
        if e["fotos"] or offen:                          # Schritt 523: auch in Ordnern nur mit Videos
            fg, bg = (S.GELB_SCHRIFT, S.GELB_HELL) if veraltet or art == "offen" else (S.GRUEN, S.GRUEN_HELL)
            tk.Label(r, text=_sp_text("ergebnis", "veraltet") if veraltet else text, font=(S.SCHRIFT, 10, "bold"),
                     fg=S.TEXT if bg == S.GELB_HELL else fg, bg=bg, padx=S.px(12), pady=S.px(6), justify="left", anchor="w",
                     wraplength=S.px(760)).pack(anchor="w", pady=(0, S.px(8)))
        tabelle = tk.Frame(r, bg=S.KARTE)
        tabelle.pack(fill="x")
        # Schritt 431 (Nutzer 17.12.2026: „die Buttons ganz rechts sind fehlplaziert“): direkt neben dem Text, bündig
        tabelle.columnconfigure(1, minsize=S.px(330))
        tabelle.columnconfigure(3, weight=1)
        self.pruefung_knoepfe = {}
        for z, p in enumerate(punkte):
            farbe = S.GRAU if veraltet else {"offen": S.GELB, "ok": S.GRUEN}.get(p["stufe"], S.AKZENT)
            tk.Label(tabelle, text="✓" if p["stufe"] == "ok" else "●", font=(S.SCHRIFT, 11, "bold"), fg=farbe, bg=S.KARTE,
                     width=2).grid(row=z, column=0, sticky="n", pady=S.px(3))
            t = tk.Frame(tabelle, bg=S.KARTE)
            t.grid(row=z, column=1, sticky="ew", pady=S.px(4))
            tk.Label(t, text=p["titel"], font=(S.SCHRIFT, 10, "bold" if p["stufe"] == "offen" else "normal"), fg=S.TEXT,
                     bg=S.KARTE, justify="left", anchor="w", wraplength=S.px(620)).pack(anchor="w")
            if p["text"]:
                tk.Label(t, text=p["text"], font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE, justify="left", anchor="w",
                         wraplength=S.px(620)).pack(anchor="w")
            if p["aktion"]:
                kn = gui_stil.Knopf(tabelle, _sp_text("knoepfe", p["aktion"]),
                                    lambda a=p["aktion"], ziel=p["ziel"]: self.pruefung_aktion(a, ziel),
                                    art="primaer" if p["schl"] == naechster else "sekundaer")
                kn.grid(row=z, column=2, sticky="nw", padx=(S.px(24), 0), pady=S.px(2))
                self.pruefung_knoepfe[p["schl"]] = kn
            if p.get("zweite"):                              # Schritt 446
                a2, ziel2 = p["zweite"]
                gui_stil.Knopf(tabelle, _sp_text("knoepfe", a2), lambda a=a2, z2=ziel2: self.pruefung_aktion(a, z2),
                               art="sekundaer").grid(row=z, column=3, sticky="nw", padx=(S.px(8), 0), pady=S.px(2))
        self.werkzeug_neu_messen("pruefen")              # Schritt 469: Höhe des Inhalts hat sich geändert

    def _pruefung_geloescht_beobachten(self):
        """Schritt 445 (Nutzer 17.12.2026: „Seitdem wurde etwas geändert“ nach einem Klick auf „Ordner öffnen“, ohne dass etwas
        geändert war): erst wenn man zu Fotiqueta zurückkommt und eines der genannten Fotos fehlt, gilt das Ergebnis als
        veraltet."""
        if getattr(self, "_pruefung_beobachtet", False):
            return
        self._pruefung_beobachtet = True

        def zurueck(ereignis=None):
            e = self.pruefung_ergebnis or {}
            if e.get("veraltet") or "aehnlich" not in e:
                return
            if any(not os.path.isfile(p) for paar in e["aehnlich"][:50] for p in paar):
                self.pruefung_abgleichen()                   # Schritt 529
        self.root.bind("<FocusIn>", lambda ev: ev.widget is self.root and zurueck(), add="+")
        self.pruefung_zurueck = zurueck

    def pruefung_duplikate_ansehen(self, gruppe="duplikat"):
        """Schritt 501 (Nutzer 20.12.2026: „Dann steht aber rechts wieder ‚Duplikate suchen‘ … Das startet aber die Suche
        dann erneut … Sollte das nicht sofort auf ‚Nacharbeiten‘ springen?“): die Prüfung hat die gleichen Dateien schon
        über alle Ordner gefunden - sie gehen als Liste nach „Nacharbeiten“, das Fenster öffnet sich bei „Duplikate“.
        Keine Rückfrage „selber Ordner/über Ordner“ und keine zweite Suche mehr (die fand bei „selber Ordner“ von 936
        nur wenige). Schritt 1 des Assistenten „Ordner bereinigen“ übernimmt das Ergebnis. Gelöscht wird in
        „Nacharbeiten“ nur nach erneutem Vergleich mit dem Gegenstück."""
        e = self.pruefung_ergebnis or {}
        if not e.get("aehnlich" if gruppe == "aehnlich" else "gleich") or "ordner" not in e:
            return
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _sp_text("fehler", "laeuft"))
            return
        f = getattr(self, "nacharbeiten_fenster", None)
        try:
            if f and f.fenster.winfo_exists() and f.papierkorb_laeuft_melden():
                return                                   # dort wird gerade gelöscht - die Liste nicht austauschen
        except tk.TclError:
            pass
        try:
            if gruppe == "aehnlich":                     # Schritt 530
                n, angaben = len(ft_nacharbeiten.offene_paare(e["ordner"])["aehnlich"] or ()), None
                n = n or ft_nacharbeiten.aehnlich_uebernehmen(e["ordner"], e["aehnlich"], e.get("vollstaendig") or ())
            else:
                n, angaben = ft_pruefung.pruefung_duplikate_uebernehmen(e)
        except OSError as ex:
            messagebox.showerror(gui_einstellungen.TITEL, _sp_text("fehler", "merken", fehler=ex))
            return
        if not n:                                        # alle schon weg - das Ergebnis stimmt nicht mehr
            self.pruefung_veraltet()
            messagebox.showinfo(gui_einstellungen.TITEL, _sp_text("fehler", "keine_mehr"))
            return
        if angaben and hasattr(self, "_ablauf_merken"):
            self._ablauf_merken("duplikate", angaben, weiter=False, ordner=e["ordner"])
        if hasattr(self, "uebrig_zeigen"):
            self.uebrig_zeigen()
        nf = self.nacharbeiten_oeffnen()
        if nf is not None:
            nf.filter.set(gruppe)
            nf.fuelle()

    def pruefung_aktion(self, aktion, ziel=None):
        """Knopf einer Zeile: dorthin führen, wo es erledigt wird."""
        if aktion == "duplikate":
            self.pruefung_duplikate_ansehen()
        elif aktion == "paare_vergleichen":
            self.pruefung_duplikate_ansehen("aehnlich")
        elif aktion == "bereinigen":
            self.zeige_seite("bereinigen")
        elif aktion == "angaben":
            self.zeige_seite("ordnerangaben")
            self.ordner_angaben_oeffnen(ziel)
        elif aktion == "paar_ansehen":
            da = [p for p in ziel if os.path.isfile(p)]
            if da:
                self._pruefung_geloescht_beobachten()
                self.tageditor_oeffnen(ft_pruefung.gemeinsamer_ordner(da), auswahl=da, nur=True)
            else:
                self.pruefung_veraltet()
        elif aktion == "ordner_oeffnen":
            gui_system.oeffne(ziel)
            self._pruefung_geloescht_beobachten()    # dort wird von Hand gelöscht
        else:
            self.zeige_seite("taggen", "durchlauf")
