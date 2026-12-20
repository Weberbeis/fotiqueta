"""Fotiqueta: Reiter Fotos taggen, Metadaten schreiben, Schlagwörter, KI-Einstellungen.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import re
import time
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_ordnerangaben                # Ordner-Angaben: feste Tags + Ort je Ordner (Schritt 114)
import ft_alben                        # Schritt 329: Alben anzeigen („Venezuela › Venezuela 2019“)
import ft_tageditor                    # Schritt 342: Ordner-Angaben in die Fotos schreiben (lesen, vormerken, schreiben)
import ft_sicherung                    # Schritt 396: Herkunft „Ordner-Angaben“ für die Sicherung
import threading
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
import ft_sprache
import ft_inhalt                       # Schritt 236: Sprache der Tags


def _se_text(*pfad, **werte):
    """Schritt 218 (Regel 8): Texte der Unterreiter von „Fotos taggen“, der Seite „Technik & System“ und des Dialogs
    „Feste Tags & Ort je Ordner“ (Datei sprachen\\<sprache>\\seite_einstellungen.json)."""
    return ft_sprache.text("seite_einstellungen", *pfad, **werte)


class SeiteEinstellungen:
    """Reiter Fotos taggen, Metadaten schreiben, Schlagwörter, KI-Einstellungen - Teil des Hauptfensters (App erbt davon)."""

    def baue_reiter_fotos_taggen(self, seite, werte):
        # Modus: seit Schritt 151 der Umschalter oben auf der Seite „Fotos taggen“ (setze_modus); gespeichert werden
        # weiter die zwei Schalter NUR_VERGLEICHEN / NUR_ANALYSIEREN. Hier bleibt der Rahmen „Ablauf“.
        g = self.gruppe(seite, _se_text("gruppen", "ablauf"), 0, 0)
        analyse = self.vars["NUR_ANALYSIEREN"] = tk.BooleanVar(value=werte["NUR_ANALYSIEREN"])
        vergleich = self.vars["NUR_VERGLEICHEN"] = tk.BooleanVar(value=werte["NUR_VERGLEICHEN"])
        self.modus = tk.StringVar()

        def modus_aus_schaltern(*_):
            self.modus.set("analyse" if analyse.get() else "vergleich" if vergleich.get() else "normal")
        analyse.trace_add("write", modus_aus_schaltern)
        vergleich.trace_add("write", modus_aus_schaltern)
        modus_aus_schaltern()
        hilfe = {f[0]: f[3] for f in gui_einstellungen.FELDER}
        zz = ttk.Frame(g)
        zz.grid(row=0, column=0, columnspan=3, sticky="w")
        self.kurzfeld(zz, "VERGLEICH_NAME", werte, _se_text("beschriftung", "vergleich_name"), breite=28)
        self.vergleich_name_zeile = zz       # Schritt 151: außerhalb des Vergleichsmodus ausgegraut (_modus_zeigen)
        pz = ttk.Frame(g)
        pz.grid(row=6, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.kurzfeld(pz, "PROBELAUF_AKTIV", werte, _se_text("beschriftung", "probelauf"))
        w = self.kurzfeld(pz, "PROBELAUF_ANZAHL", werte, breite=5)
        w.pack_configure(padx=4)
        rest = ttk.Label(pz, text=_se_text("beschriftung", "probelauf_rest"))
        rest.pack(side="left")
        gui_dialoge.Hinweis(rest, hilfe["PROBELAUF_ANZAHL"])
        self._merke_feld("PROBELAUF_ANZAHL", [rest])     # wird mit dem Probelauf ausgegraut (Nutzer 27.11.2026)
        # Schritt 328 (Nutzer 13.12.2026: „Hier sollte man das Erstellen der Berichte aus- und einschalten können“)
        # Schritt 333: in einer Zeile mit dem Inhaltsverzeichnis - „Am Ende speichern: ✓ Lauf-Übersicht ✓ Inhaltsverzeichnis“
        # (zwei Dinge, die am Laufende als HTML entstehen; was sie unterscheidet, sagt der Hinweis an jedem Häkchen)
        hz = ttk.Frame(g)
        hz.grid(row=7, column=0, columnspan=3, sticky="w", pady=(4, 0))
        ttk.Label(hz, text=_se_text("beschriftung", "am_ende")).pack(side="left", padx=(0, 6))
        self.kurzfeld(hz, "UEBERSICHT_ERSTELLEN", werte, _se_text("beschriftung", "uebersicht_kurz"))
        w = self.kurzfeld(hz, "INHALTSVERZEICHNIS_ERSTELLEN", werte, _se_text("beschriftung", "verzeichnis_kurz"))
        w.pack_configure(padx=(12, 0))
        # Nicht gespeichert und nach jedem Lauf wieder aus - sonst fährt der Rechner Tage später unerwartet herunter
        self.herunterfahren = tk.BooleanVar(value=False)
        h = ttk.Checkbutton(g, text=_se_text("herunterfahren", "text"), variable=self.herunterfahren)
        h.grid(row=10, column=0, columnspan=3, sticky="w", pady=(2, 0))      # Schritt 403: ganz unten (Nutzer)
        gui_dialoge.Hinweis(h, _se_text("herunterfahren", "hinweis",
                                        minuten=gui_system.HERUNTERFAHREN_SEKUNDEN // 60))
        # Schritt 403 (Nutzer 16.12.2026: statt Gesicht-Symbol und „ändern …“, das untergeht, „einfach eine Checkbox“):
        # dasselbe Häkchen wie auf der Seite „Gesichter“ (eine Variable, kurzfeld dort übernimmt sie); der Zusatz rechts
        # nennt nur, wenn es im Vergleichsmodus nicht wirkt (gesichter_zeile_zeigen)
        # Schritt 405 (Nutzer 16.12.2026: „ja, gute Idee“): darunter genauso das Häkchen für die Haustiere
        self.mitsuchen = {}                              # Einstellung -> (Häkchen, Zusatz)
        for reihe, k in ((8, "GESICHTER_IM_LAUF"), (9, "TIERE_IM_LAUF")):
            _, _, beschriftung, hinweis, _ = next(f for f in gui_einstellungen.FELDER if f[0] == k)
            self.vars[k] = tk.BooleanVar(value=werte[k])
            mz = ttk.Frame(g)
            mz.grid(row=reihe, column=0, columnspan=3, sticky="w", pady=(2, 0))
            haken = ttk.Checkbutton(mz, text=beschriftung, variable=self.vars[k])
            haken.pack(side="left")
            gui_dialoge.Hinweis(haken, hinweis)
            zusatz = ttk.Label(mz, text="", foreground=gui_stil.GRAU)
            zusatz.pack(side="left", padx=(6, 0))
            self.mitsuchen[k] = (haken, zusatz)
        self.gesichter_haken, self.gesichter_zeile = self.mitsuchen["GESICHTER_IM_LAUF"]

        g = self.gruppe(seite, _se_text("gruppen", "ueberspringen"), 0, 1)
        for z, k in enumerate(("GLEICHES_MODELL_UEBERSPRINGEN", "BEREITS_GETAGGTE_UEBERSPRINGEN",
                               "EXIFTOOL_MARKER_UEBERSPRINGEN", "PROBLEMBILDER_UEBERSPRINGEN", "UNSCHAERFE_HINWEIS")):
            # Schritt 197 (Nutzer 29.11.2026): „…Personen allein zählen nicht)“ wurde rechts abgeschnitten - steht im Hinweis
            beschriftung = {"BEREITS_GETAGGTE_UEBERSPRINGEN": _se_text("beschriftung", "bereits_getaggte"),
                            "EXIFTOOL_MARKER_UEBERSPRINGEN": _se_text("beschriftung", "marker")}.get(k)
            self.feld(g, k, z, werte, beschriftung=beschriftung)
        uz = ttk.Frame(g)
        uz.grid(row=5, column=0, columnspan=3, sticky="w", padx=(22, 0))
        self.kurzfeld(uz, "UNSCHAERFE_GRENZE", werte, _se_text("beschriftung", "unschaerfe_grenze"), breite=6)

        # Schritt 121: eigener Rahmen (vorher im Rahmen „Ortsdaten“ – dort sah es nach „nur Ort“ aus); der Titel sagt,
        # dass die Angaben auch für Unterordner gelten (Nutzerwunsch 24.11.2026)
        # Schritt 151, Nachtrag 2 (Nutzer 27.11.2026): „Ordner-Angaben“ klang nach Ordnerwahl - jetzt „Feste Tags & Ort“
        # Nutzer 27.11.2026: „Das geht ganz leicht nebeneinander“ - links Feste Tags & Ort, rechts Ortsdaten
        g = self.gruppe(seite, _se_text("gruppen", "feste_tags"), 1, 0)
        oz = ttk.Frame(g)
        oz.grid(row=0, column=0, columnspan=3, sticky="w")
        k = ttk.Button(oz, text=_se_text("feste_tags_knopf"), command=self.ordner_angaben_oeffnen)
        k.pack(side="left")
        gui_dialoge.Hinweis(k, gui_texte.FESTE_TAGS_HINWEIS)
        # Schritt 129: der Dialog bleibt (schnell für einen Ordner), daneben der Weg in den Tag-Editor
        k = ttk.Button(oz, text=_se_text("tageditor", "text"), command=self.tageditor_oeffnen)
        k.pack(side="left", padx=(6, 0))
        gui_dialoge.Hinweis(k, _se_text("tageditor", "hinweis"))
        self.ordner_angaben_info = ttk.Label(oz, text="", foreground=gui_stil.GRAU)
        self.ordner_angaben_info.pack(side="left", padx=(10, 0))
        # Schritt 375 (externe Prüfung H3): die Zahl kommt aus der Prüfung im Hintergrund (gui_haupt.workflow_stand_
        # pruefen) - vorher durchsuchte jeder Tastendruck im Feld „Bilderordner“ den Ordner im Vordergrund (bei „C:\“
        # das ganze Laufwerk, die Oberfläche stand still)

        g = self.gruppe(seite, _se_text("gruppen", "ortsdaten"), 1, 1)
        # kurze Beschriftungen (die Erklärung steht im Hinweis), damit die halbe Breite reicht
        self.feld(g, "GPS_ZU_ORT_AUFLOESEN", 0, werte, beschriftung=_se_text("beschriftung", "gps"))
        # Schritt 419 (Nutzer 16.12.2026: „einfaches Checkbox für „GPS verwenden“ vor/nach KI und ohne geht auch“): Häkchen und
        # Umschalter als ein Satz direkt nebeneinander, der Umschalter bündig mit den Feldern darunter
        self.feld_widgets["GPS_ZU_ORT_AUFLOESEN"][1][-1].grid_configure(columnspan=1)
        # Schritt 418 (Nutzer 16.12.2026: „mit Button bei GPS-Daten „vorher/nachher“ an OpenStreetMap senden“)
        self.vars["GPS_ORT_AN_KI"] = tk.BooleanVar(value=bool(werte["GPS_ORT_AN_KI"]))
        seg = gui_stil.segment_leiste(g)
        seg.grid(row=0, column=1, columnspan=2, sticky="w", padx=(6, 0))   # ohne pady: die Seite passt sonst nicht (Windows)
        wahl = []
        for an, schl in ((True, "vorher"), (False, "nachher")):
            r = ttk.Radiobutton(seg, text=_se_text("ort_wann", schl, "text"), variable=self.vars["GPS_ORT_AN_KI"], value=an,
                                style="Flach.Filter.Toolbutton")
            r.pack(side="left", padx=1, pady=0)
            gui_dialoge.Hinweis(r, _se_text("ort_wann", schl, "hinweis"))
            wahl.append(r)
        gui_stil.segment_breite_fest(wahl)                             # Schritt 422
        self._merke_feld("GPS_ORT_AN_KI", wahl)
        vl = ttk.Label(g, text=_se_text("beschriftung", "vorsilben"))
        vl.grid(row=1, column=0, sticky="w", pady=2)
        # Ein Eintrag über die volle Breite (Wunsch des Nutzers) - der Wert bleibt eine mit Komma getrennte Liste
        self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"] = tk.StringVar(value=werte["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e = ttk.Entry(g, textvariable=self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(6, 0), pady=2)
        for t in (vl, e):
            gui_dialoge.Hinweis(t, hilfe["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        self._merke_feld("ORTSNAMEN_VORSILBEN_ENTFERNEN", [vl, e])   # Schritt 281: wird bei „Nur analysieren“ grau
        self.feld(g, "GEO_MAX_FEHLER", 2, werte, beschriftung=_se_text("beschriftung", "geo_fehler"))

    def ordner_angaben_info_zeigen(self, anzahl=None):
        """Schritt 114: kurze Anzeige neben dem Knopf - wie viele Ordner-Angaben für den Bilderordner gelten.
        Schritt 375: anzahl kommt aus der Prüfung im Hintergrund; ohne anzahl wird gezählt (nur gezielte Aufrufe)."""
        try:
            ordner = self.vars["BILD_ORDNER"].get().strip() if "BILD_ORDNER" in self.vars else ""
            n = anzahl if anzahl is not None else (
                len(ft_ordnerangaben.ordner_angaben_liste(ordner)) if ordner and os.path.isdir(ordner) else 0)
            self.ordner_angaben_info.configure(text=_se_text("ordner_angaben_info", anzahl=n) if n else "")
        except (tk.TclError, AttributeError, OSError):
            pass

    def ordner_angaben_oeffnen(self, ordner=None, zurueck=None):
        """Schritt 114: „Ordner-Angaben“ - feste Tags und Ort je Ordner (gilt für Unterordner mit). Seit Schritt 307
        ein eigenes Fenster mit Ordnerbaum, Angaben und Übersicht (Nutzer 11.12.2026: „Zurück zum eigenen Fenster“) -
        ist es schon offen, kommt es nach vorne und lädt den aktuellen Bilderordner."""
        basis = self.vars["BILD_ORDNER"].get().strip()
        if not basis or not os.path.isdir(basis):
            messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "bilderordner_fehlt"))
            return
        # Schritt 366 (Nutzer 13.12.2026: „Es sollte nur in einem Fenster bearbeitet werden können … wenn ich den
        # Tag-Editor starte, muss Ordner-Angaben geschlossen werden – eventuell Rückfrage auf Ungespeichertes – und
        # umgekehrt“): ein offener Tag-Editor wird erst geschlossen (ungeschriebene Änderungen: schreiben/verwerfen/
        # abbrechen); kam der Aufruf aus dem Tag-Editor, öffnet er sich beim Schließen hier wieder beim selben Ordner
        t = getattr(self, "tageditor_fenster", None)
        try:
            t_offen = bool(t) and not t.geschlossen and t.fenster.winfo_exists()
        except (tk.TclError, AttributeError):
            t_offen = False
        if t_offen:
            wahl = t.offene_fragen("Fenster")
            if wahl is None:
                return
            if wahl == "schreiben":
                t.schreiben(alle=True, bestaetigt=True, danach_schliessen=True)

                def warten(n=0):                         # erst öffnen, wenn geschrieben und geschlossen ist
                    if t.geschlossen:
                        self.ordner_angaben_oeffnen(ordner, zurueck)
                    elif n < 1200:
                        self.root.after(250, lambda: warten(n + 1))
                self.root.after(250, warten)
                return
            t.zerstoeren()
        # Nutzer 13.12.2026 (Schritt 345): aus dem Tag-Editor geöffnet -> beim Schließen zurück in den Tag-Editor statt
        # ins Hauptfenster. Schritt 366: zurueck = (oberster Ordner, gewählter Ordner) des Tag-Editors
        self.ordner_angaben_zurueck = zurueck
        d = getattr(self, "ordner_angaben_dialog", None)
        try:
            offen = bool(d) and d.winfo_exists()
        except tk.TclError:
            offen = False
        if not offen:
            self.ordner_angaben_fenster()
        else:
            gui_dialoge.fenster_nach_vorne(d)
        self.ordner_angaben_auffrischen()
        # Schritt 342: aus dem Tag-Editor („Ordner-Angaben bearbeiten …“) gleich den dort gewählten Ordner zeigen
        kn = getattr(self, "ordner_angaben_knoepfe", None)
        if ordner and kn and os.path.isdir(ordner) and os.path.normcase(os.path.abspath(ordner)) != os.path.normcase(
                os.path.abspath(self.ordner_angaben_werte["ordner"].get() or ".")) and kn["weiter"]():
            self.ordner_angaben_werte["ordner"].set(os.path.normpath(ordner))
            kn["laden"]()
            kn["markieren"]()
            kn["baum_zeigen"](ordner)

    def ordner_angaben_schliessen(self):
        """Schritt 366: Fenster „Ordner-Angaben“ schließen, bevor der Tag-Editor aufgeht - Ungespeichertes erst
        erfragen. False = abgebrochen (dann bleibt es offen und der Tag-Editor öffnet nicht)."""
        d = getattr(self, "ordner_angaben_dialog", None)
        try:
            offen = bool(d) and d.winfo_exists()
        except tk.TclError:
            offen = False
        if not offen:
            return True
        kn = getattr(self, "ordner_angaben_knoepfe", None)
        if kn and not kn["weiter"]():
            return False
        self.ordner_angaben_zurueck = None
        try:
            d.destroy()
        except tk.TclError:
            pass
        return True

    def ordner_angaben_auffrischen(self):
        """Seite „Ordner-Angaben“ wird gezeigt: Bilderordner geändert -> dessen Angaben laden (ungespeicherte Eingaben
        vorher sichern lassen), Liste neu."""
        kn = getattr(self, "ordner_angaben_knoepfe", None)
        if not kn:
            return
        basis = self.vars["BILD_ORDNER"].get().strip()
        if os.path.normcase(basis) != os.path.normcase(kn["basis"][0]):
            if kn["basis"][0] and not kn["weiter"]():
                return
            kn["basis"][0] = basis
            self.ordner_angaben_werte["ordner"].set(basis)
            kn["laden"]()
            kn["baum_fuellen"]()
        kn["liste_fuellen"]()
        kn["markieren"]()

    def ordner_angaben_punkte_auffrischen(self):
        """Schritt 355: Punkte in Ampelfarbe in beiden Ordnerbäumen (Fenster „Ordner-Angaben“, Tag-Editor) nachziehen."""
        for f in (getattr(self, "ordner_angaben_baum_auffrischen", None),
                  getattr(getattr(self, "tageditor_fenster", None), "knoten_bilder_setzen", None)):
            if f:
                try:
                    f()
                except (tk.TclError, AttributeError):
                    pass
        if hasattr(self, "workflow_stand_pruefen"):              # Schritt 402: „!“/✓ in der Seitenleiste
            self.workflow_stand_pruefen()

    def ordner_angaben_in_fotos(self, ctx, nach_speichern=False):
        """Schritt 342 (vorher im Tag-Editor, Schritt 339): die Ordner-Angaben, die für die Fotos des Ordners gelten
        (eigene aus den Feldern + geerbte; Unterordner mit eigenen Angaben behalten ihre), in die Fotos schreiben. Liest
        erst die Fotos des Ordners samt Unterordnern (Fortschritt, Abbrechen), dann Rückfrage (eigen/geerbt getrennt,
        „Speichern und in N Fotos schreiben“) - nach „Angaben speichern“ (nach_speichern) ohne zweite Rückfrage -,
        dann speichern (falls geändert) und schreiben wie der Tag-Editor (Sicherung, Stoppen, Fortschritt im
        Hauptfenster)."""
        S = gui_stil
        d, werte = ctx["d"], ctx["werte"]
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _se_text("dialog", "schreiben", "lauf_laeuft"), parent=d)
            return
        # Schritt 375 (externe Prüfung H4): wie der Tag-Editor die aktuellen Einstellungen übernehmen (Sicherungsordner,
        # ExifTool) - sonst schrieb dieses Fenster mit dem Stand vom letzten Lauf
        fehler = gui_einstellungen.uebernehme_einstellungen(self.werte(), pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "schreiben", "korrigieren",
                                                                   liste="\n- ".join(fehler)), parent=d)
            return
        for e in ctx["eingaben"]:
            e.uebernehmen()
        # Schritt 425 (Zufallstest): Datei inzwischen anderswo geändert und hier nichts eingegeben - erst neu laden, sonst
        # wurde mit dem alten Stand verglichen („Nichts zu schreiben“) und der neue als erledigt abgehakt
        if "extern_pruefen" in ctx:
            ctx["extern_pruefen"]()
        ordner = werte["ordner"].get()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "bilderordner_fehlt"), parent=d)
            return
        eigene = ft_ordnerangaben.ordner_angaben_aus_eingabe(werte["tags"].get(), werte["ort"].get(),
                                                             werte["bundesland"].get(), werte["land"].get(),
                                                             alben=werte["alben"].get())
        geaendert = ctx["geaendert"]()
        stand = {"nr": 0, "gesamt": 0, "infos": None, "fehler": None, "abbruch": False, "abgebrochen": False,
                 "entfernte": []}
        z = ft_zahlen.zahl

        def lesen():
            try:
                pfade = ft_tageditor.editor_dateien(ordner, True, abbruch=lambda: stand["abbruch"])
                stand["gesamt"] = len(pfade)
                stand["infos"] = ft_tageditor.editor_lies_dateien(pfade, abbruch=lambda: stand["abbruch"],
                                                                  fortschritt=lambda n, g, teil: stand.update(nr=n))
                # Schritt 425: Ordner darunter, in denen ein Album herausgenommen, aber noch nicht erledigt ist (hier im
                # Hintergrund gesucht - auf einem NAS dauert der Durchlauf)
                stand["entfernte"] = list(ft_ordnerangaben.ordner_angaben_entfernte_unter(ordner))
            except ft.ExifToolAbgebrochen:
                stand["abgebrochen"] = True
            except Exception as fehler:
                stand["fehler"] = fehler

        def abbrechen():
            stand["abbruch"] = True

        def ui(liest):
            ctx["liest"] = liest
            try:
                d.configure(cursor="watch" if liest else "")
                for b in ctx["knoepfe"]:
                    if liest:
                        b.configure(state="disabled")
                if liest:
                    ctx["abbrechen"].befehl = abbrechen          # gui_stil.Knopf ruft befehl beim Klick
                    ctx["abbrechen"].pack(side="left", padx=(S.px(8), 0))
                else:
                    ctx["abbrechen"].pack_forget()
                    ctx["status"].configure(text="")
                    ctx["zeigen"]()
            except tk.TclError:
                pass

        def abholen():
            try:
                if not d.winfo_exists():
                    return
            except tk.TclError:
                return
            if th.is_alive():
                ctx["status"].configure(text=_se_text("dialog", "schreiben", "lesen", nr=z(stand["nr"]),
                                                      gesamt=z(stand["gesamt"])) if stand["gesamt"]
                                        else _se_text("dialog", "schreiben", "lesen_start"))
                d.after(200, abholen)
                return
            ui(False)
            if stand["abgebrochen"]:
                return
            if stand["fehler"]:
                messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "schreiben", "lesefehler",
                                                                       fehler=stand["fehler"]), parent=d)
                return
            weiter(stand["infos"] or {})

        def erledigt():
            """Schritt 369/392: herausgenommene Alben stehen in keinem Foto mehr - Merkliste leeren, rote Chips weg.
            Schritt 425: auch in den Unterordnern (ihre Fotos sind mit gelesen und geschrieben)."""
            try:
                for o in dict.fromkeys([ordner] + stand["entfernte"]):
                    ft_ordnerangaben.ordner_angaben_entfernt_erledigt(o)
            except OSError:
                return False
            g = ctx.get("geladen")
            if g is not None and os.path.normcase(werte["ordner"].get()) == os.path.normcase(ordner):
                g["angaben"] = ft_ordnerangaben.ordner_angaben_lesen(ordner)   # Schritt 357: erledigt
                try:
                    ctx["neu_laden"]()                  # Schritt 369: rote Chips weg, Liste nachziehen
                except (KeyError, tk.TclError):
                    pass
            return True

        def weiter(infos):
            wirksam = ft_tageditor.editor_oa_wirksam(sorted(infos), ordner, eigene)
            betroffen = ft_tageditor.editor_oa_betroffen(infos, {}, wirksam)
            # Schritt 357 (Nutzer 13.12.2026: Album „Dezember“ gelöscht, „In die Fotos schreiben“ – „Nichts zu
            # schreiben“, das Album blieb in den 43 Fotos): seit dem Laden herausgenommene Alben/feste Tags auch aus
            # den Fotos nehmen (nur, was keine andere Ordner-Angabe weiter verlangt)
            # Schritt 358: Vergleich mit allem, was seit dem Laden in den Ordner-Angaben stand (auch zwischendurch
            # gespeichert) - nicht nur mit dem Stand beim Laden
            _datei = ft_ordnerangaben.ordner_angaben_lesen(ordner)
            vorher = ft_tageditor.editor_oa_vereint((ctx.get("geladen") or {}).get("angaben"), _datei,
                                                    {"alben": _datei.get("alben_entfernt", [])})   # Schritt 369
            weg_alben, weg_tags = ft_tageditor.editor_oa_entfernt(vorher, eigene)
            heraus = ft_tageditor.editor_oa_heraus_betroffen(infos, wirksam, weg_alben, weg_tags)
            zusammen = set(betroffen) | set(heraus)
            alle = [p for p in wirksam if p in zusammen]
            ganz = ft_tageditor.editor_alle_gelesen(infos, stand["gesamt"])     # Schritt 425: nur dann etwas abhaken

            def entfernte():                             # auch die der Unterordner (Schritt 425)
                return [k for o in [ordner] + stand["entfernte"]
                        for k in ft_ordnerangaben.ordner_angaben_lesen(o)["alben_entfernt"]]
            entfernt = entfernte()                       # vor dem Abhaken, für die Meldung
            if not geaendert and ganz:                   # Schritt 355: Stand für die Punkte im Ordnerbaum merken
                ft_ordnerangaben.ordner_angaben_stand_merken(ordner, infos, alle)   # Schritt 402: auch Herauszunehmendes
                self.ordner_angaben_punkte_auffrischen()
            if not alle:
                kopf = _se_text("dialog", "schreiben", "nichts_kopf")
                abschnitte = [("info", _se_text("dialog", "schreiben", "nichts"))]
                symbol, farbe_kopf = "information", gui_dialoge.REITER_FARBE
                if geaendert:                          # Schritt 357/358: gespeichert - grün, ein klarer Satz
                    if ctx["speichern"]() is not True:
                        return                         # Schritt 425: nicht gespeichert (oder anderen Stand übernommen)
                    # Schritt 425 (Code-Durchsicht): die Angaben stehen schon in allen Fotos - vorher blieb „noch nicht in
                    # die Fotos geschrieben“ (gelbes „!“) trotz der Meldung „steht schon alles“ stehen
                    entfernt += entfernte()
                    if ganz:
                        ft_ordnerangaben.ordner_angaben_stand_merken(ordner, infos, [])
                        self.ordner_angaben_punkte_auffrischen()
                    kopf = _se_text("dialog", "schreiben", "gespeichert_kopf")
                    abschnitte = [("ergebnis", _se_text("dialog", "schreiben", "nichts_gespeichert")),
                                  ("info", _se_text("dialog", "schreiben", "nichts"))]
                    symbol, farbe_kopf = "ampel_gruen", gui_stil.GRUEN
                # Schritt 392 (Nutzertest 16.12.2026: Album nach „Rückgängig“ herausgenommen): steht es in keinem Foto
                # mehr, ist auch die Merkliste erledigt - sonst blieb „Wird entfernt“ bis zum nächsten Lauf stehen
                if entfernt and ganz:
                    if erledigt():
                        self.ordner_angaben_punkte_auffrischen()
                        abschnitte = [("ergebnis", _se_text("dialog", "schreiben", "entfernt_nirgends", liste=", ".join(
                            ft_alben.album_anzeige_lang(k) for k in dict.fromkeys(entfernt))))]
                        symbol, farbe_kopf = "ampel_gruen", gui_stil.GRUEN
                gui_dialoge.waehle_knopf(d, gui_dialoge.abschnitte_text(kopf, abschnitte),
                                         [(ft_sprache.text("allgemein", "ok"), None)], kopf=kopf,
                                         kopf_farbe=farbe_kopf, symbol=symbol, abschnitte=abschnitte, primaer=0)
                return
            if not nach_speichern or heraus:            # Schritt 357: Herausnehmen immer erst zeigen
                w = ft_ordnerangaben.ordner_angaben_fuer_foto(os.path.join(ordner, "x.jpg"), ersatz={ordner: eigene})
                eigen_o = os.path.normcase(os.path.abspath(ordner))

                def herkunft(text, quelle):
                    if quelle and os.path.normcase(os.path.abspath(quelle)) != eigen_o:
                        return text + _se_text("dialog", "schreiben", "geerbt", ordner=os.path.basename(quelle))
                    return text
                punkte = []
                if w.get("tags"):
                    punkte.append((True, herkunft(_se_text("dialog", "schreiben", "tags", tags=", ".join(w["tags"])),
                                                  w.get("quelle_tags"))))
                for n, q in zip(w.get("alben", []), w.get("quelle_alben", [])):
                    punkte.append((True, herkunft(_se_text("dialog", "schreiben", "album",
                                                           album=ft_alben.album_anzeige_lang(n)), q)))
                if ft_ordnerangaben.ordner_angaben_ort(w):
                    punkte.append((True, herkunft(_se_text("dialog", "schreiben", "ort",
                                                           ort=ft_ordnerangaben.ordner_angaben_ort_text(w)),
                                                  w.get("quelle_ort"))))
                abschnitte = [("ordner", (gui_texte.kurzer_pfad(ordner), ordner))]
                if punkte and betroffen:
                    abschnitte.append(("punkte", punkte))
                if heraus:                               # Schritt 357: was herausgenommen wird, als gelber Kasten
                    # Schritt 407: kurzer Satz „Wird aus 59 Fotos genommen: Album „Dezember“ (samt Unteralben)“
                    weg = [_se_text("dialog", "schreiben", "heraus_album", album=ft_alben.album_anzeige_lang(n))
                           for n in ft_tageditor.editor_oa_weg_namen(infos, wirksam, weg_alben)]    # 425: auch Unterordner
                    weg += [_se_text("dialog", "schreiben", "heraus_tag", tag=t) for t in weg_tags]
                    abschnitte.append(("ansehen", _se_text("dialog", "schreiben", "heraus", liste=", ".join(weg),
                                                           anzahl=len(heraus))))
                abschnitte.append(("info", _se_text("dialog", "schreiben", "fotos" if not heraus else "fotos_aendern",
                                                    anzahl=len(alle), gesamt=z(len(wirksam)))))
                if ft_ordnerangaben.ordner_angaben_ort(w):
                    abschnitte.append(("klein", _se_text("dialog", "schreiben", "ort_gps")))
                if any(v.get("quelle_tags") != w.get("quelle_tags") or v.get("quelle_ort") != w.get("quelle_ort")
                       or v.get("alben") != w.get("alben") for v in wirksam.values()):
                    abschnitte.append(("klein", _se_text("dialog", "schreiben", "unterordner")))
                sicherung, farbe = gui_dialoge.sicherung_teil(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
                abschnitte.append(("klein", sicherung))
                # Schritt 359: wird etwas herausgenommen, gelb (bitte ansehen) statt grün
                if not gui_dialoge.rueckfrage(d, _se_text("dialog", "schreiben", "kopf"), abschnitte,
                                              _se_text("dialog", "schreiben", "knopf_speichern" if geaendert else "knopf",
                                                       anzahl=len(alle)), farbe=S.TEXT if heraus else farbe,
                                              symbol="ampel_gelb" if heraus else "question"):
                    return
            # Schritt 425 (Code-Durchsicht): „True“ = diese Eingaben sind gespeichert. Wurde die Datei inzwischen anderswo
            # geändert und der Nutzer übernimmt den gespeicherten Stand, gelten sie nicht mehr - vorher kamen die
            # verworfenen Eingaben trotzdem in die Fotos
            if geaendert and ctx["speichern"]() is not True:
                return
            aend = {}
            for p in alle:
                a = ft_tageditor.editor_aenderung_neu()
                ft_tageditor.editor_oa_herausnehmen(infos[p], a, wirksam[p], weg_alben, weg_tags)   # Schritt 357
                ft_tageditor.editor_oa_vormerken(infos[p], a, wirksam[p])
                aend[p] = a
            erg = {}

            def schreiben():
                feste = {p: wirksam[p].get("tags", []) for p in aend}           # Schritt 425: KI-Tags bleiben KI-Tags
                ok, fehler_, _fertig = ft_tageditor.editor_schreiben(ordner, aend, infos, feste=feste,
                                                                        art=ft_sicherung.ART_ORDNERANGABEN)
                erg["ok"], erg["fehler"] = ok, fehler_
                gui_texte.melde_schreib_ergebnis(_se_text("dialog", "schreiben", "was"), ok, fehler_)

            def nachher():
                # Schritt 355: jetzt steht alles drin. Code-Prüfung 13.12.2026: nur, wenn WIRKLICH alle Fotos geschrieben
                # sind - nach „Stoppen“ ist ok kleiner und es gibt keine Fehler; vorher galt das als „alles erledigt“
                # (grüner Punkt, Merkliste „entfernt“ geleert, obwohl Fotos fehlten)
                soll = sum(1 for a_ in aend.values() if not ft_tageditor.editor_leer(a_))
                if ganz and erg.get("ok") is not None and not erg.get("fehler") and erg.get("ok", 0) >= soll:
                    ft_ordnerangaben.ordner_angaben_stand_merken(ordner, infos, [])
                    erledigt()                              # Schritt 369: herausgenommene Alben sind jetzt draußen
                    self.ordner_angaben_punkte_auffrischen()
                t = getattr(self, "tageditor_fenster", None)       # Tag-Editor zeigt die Fotos neu
                try:
                    if t and not t.geschlossen and t.fenster.winfo_exists():
                        t.neu_laden(auswahl_behalten=True)
                except (tk.TclError, AttributeError):
                    pass
                try:
                    if d.winfo_exists():
                        gui_dialoge.fenster_nach_vorne(d)
                        # Nutzer 13.12.2026 („Ampelfarben?“, Bild der Windows-Meldung mit blauem „i“): Ergebnis im Stil
                        # der Rückfragen - grün ohne Fehler, rot mit Fehlern
                        fehler_ = erg.get("fehler", 0)
                        abschnitte = [("ergebnis", _se_text("dialog", "schreiben", "ergebnis", anzahl=erg.get("ok", 0)))]
                        if fehler_:
                            abschnitte.append(("fehler", _se_text("dialog", "schreiben", "ergebnis_fehler",
                                                                  anzahl=fehler_).strip()))
                        abschnitte += [("klein", ft_sprache.text("dialoge", "neu_einlesen")),
                                       ("klein", _se_text("dialog", "schreiben", "rueckgaengig"))]
                        kopf = _se_text("dialog", "schreiben", "fertig_fehler" if fehler_ else "fertig")
                        gui_dialoge.waehle_knopf(d, gui_dialoge.abschnitte_text(kopf, abschnitte),
                                                 [(ft_sprache.text("allgemein", "ok"), None)], kopf=kopf,
                                                 kopf_farbe=gui_stil.ROT if fehler_ else gui_stil.GRUEN,
                                                 symbol="ampel_rot" if fehler_ else "ampel_gruen",
                                                 abschnitte=abschnitte, primaer=0)
                except tk.TclError:
                    pass
            # Schritt 375 (H4): während des Schreibens nichts ändern - das Fenster tritt zurück wie der Tag-Editor und
            # kommt danach wieder (nachher: fenster_nach_vorne)
            try:
                d.withdraw()
            except tk.TclError:
                pass
            self.tageditor_aufgabe(schreiben, _se_text("dialog", "schreiben", "aufgabe"), nach_ende=nachher)
            gui_dialoge.hauptfenster_zeigen(self, "taggen")

        ui(True)
        ctx["status"].configure(text=_se_text("dialog", "schreiben", "lesen_start"))
        th = threading.Thread(target=lesen, daemon=True)
        th.start()
        d.after(200, abholen)

    def ordner_angaben_fenster(self):
        """Fenster „Feste Tags & Ort je Ordner“ (Schritt 307: links Ordnerbaum, Mitte die Angaben des gewählten Ordners,
        rechts die Übersicht; Felder hellblau mit Stift, Schritt 304). Der Ordner ist der Bilderordner oder einer
        seiner Unterordner."""
        S = gui_stil
        d = tk.Toplevel(self.root)
        d.withdraw()                                            # erst setzen, dann zeigen
        d.title(_se_text("dialog", "titel"))
        self.ordner_angaben_dialog = d                          # für Tests
        S.karten_stil(d)
        _kopf, kopf_mitte, kopf_rechts = S.fenster_kopf(d, _se_text("dialog", "titel"), gui_system.symbol_pfad())
        tk.Label(kopf_mitte, text=_se_text("dialog", "untertitel"), font=(S.SCHRIFT, 10), fg=S.GRAU,
                 bg=S.KARTE).pack(side="left")
        basis_merk = [""]                                       # Bilderordner, für den das Fenster gerade steht
        koerper = tk.Frame(d, bg=S.BG)
        koerper.pack(fill="both", expand=True, padx=S.px(12), pady=S.px(12))
        # Nachtrag (Nutzer: „hier fehlt jetzt der Ordnerbaum, um das wirklich richtig zu machen“): links der Ordnerbaum
        # des Bilderordners (● = hat eigene Angaben), Mitte die Angaben des gewählten Ordners, rechts die Übersicht
        koerper.columnconfigure(0, weight=2, uniform="k")
        koerper.columnconfigure(1, weight=3, uniform="k")
        koerper.columnconfigure(2, weight=2, uniform="k")
        koerper.rowconfigure(0, weight=1)
        karte_b = S.karte(koerper, _se_text("dialog", "karte_baum"))
        karte_b.grid(row=0, column=0, sticky="nsew", padx=(0, S.px(10)))
        karte_l = S.karte(koerper, _se_text("dialog", "karte_angaben"), hilfe=_se_text("dialog", "erklaerung"))
        karte_l.grid(row=0, column=1, sticky="nsew", padx=(0, S.px(10)))
        karte_r = S.karte(koerper, _se_text("dialog", "karte_liste"))
        karte_r.grid(row=0, column=2, sticky="nsew")
        S.ordner_punkte_legende(karte_b.innen).pack(side="bottom", fill="x", pady=(S.px(6), 0))   # Schritt 356
        bf = tk.Frame(karte_b.innen, bg=S.KARTE)
        bf.pack(fill="both", expand=True)
        baum = ttk.Treeview(bf, show="tree", selectmode="browse", style="Ordner.Treeview")
        bsb = ttk.Scrollbar(bf, orient="vertical", command=baum.yview, style="Duenn.Vertical.TScrollbar")
        baum.configure(yscrollcommand=S.rollbalken_bei_bedarf(bsb, vor=baum))
        baum.pack(side="left", fill="both", expand=True)
        bsb.pack(side="right", fill="y")
        pfad_von = {}
        self.ordner_angaben_baum = baum                        # für Tests
        # eigener Rahmen: in karte().innen ist die Überschrift schon mit pack gesetzt - grid daneben ginge nicht
        r = tk.Frame(karte_l.innen, bg=S.KARTE)
        r.pack(fill="both", expand=True)
        r.columnconfigure(1, weight=1)
        werte = {"ordner": tk.StringVar(value=""), "tags": tk.StringVar(), "ort": tk.StringVar(),
                 "bundesland": tk.StringVar(), "land": tk.StringVar(), "alben": tk.StringVar()}    # Schritt 329
        self.ordner_angaben_werte = werte                       # für Tests

        geladen = {"angaben": None}      # Schritt 357: Angaben beim Laden - was danach herausgenommen wurde
        # Schritt 365 (Nutzer 13.12.2026: „Was ist, wenn man in beiden Fenstern – Tag-Editor und Ordner-Angaben –
        # Änderungen macht?“ - ein offenes Fenster hielt einen alten Stand; „Album umbenennen“ im Tag-Editor schrieb
        # „Advent“ in die Datei, Schließen fragte „nicht gespeichert – speichern?“ und löschte es wieder): was dieses
        # Fenster zuletzt geladen oder gespeichert hat - „geändert“ heißt jetzt: der Nutzer hat HIER etwas geändert
        stand = {"datei": None, "ordner": None}

        def stand_gilt():
            """Gehört der gemerkte Stand zum Ordner, der gerade in den Feldern steht? (Tests und manche Wege setzen den
            Ordner, ohne neu zu laden - dann wie früher mit der Datei vergleichen)"""
            o = werte["ordner"].get()
            return stand["datei"] is not None and bool(o) and stand["ordner"] is not None and \
                os.path.normcase(os.path.abspath(o)) == os.path.normcase(os.path.abspath(stand["ordner"]))

        def _norm(a):
            a = a or {}
            return ([str(t).lower() for t in a.get("tags", [])], [str(t).lower() for t in a.get("alben", [])],
                    [" ".join(str(a.get(k) or "").split()) for k in ("ort", "bundesland", "land")])

        def laden(*_):
            angaben = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get()) if werte["ordner"].get() \
                else {"tags": [], "ort": "", "bundesland": "", "land": "", "alben": []}
            geladen["angaben"] = angaben
            stand["datei"], stand["ordner"] = angaben, werte["ordner"].get()
            if "tags" in eingaben:                       # Schritt 357: Entferntes bis zum Speichern rot zeigen
                eingaben["tags"].basis_setzen(angaben["tags"])
            if "alben" in eingaben:
                # Schritt 369: gemerkte, noch nicht aus den Fotos genommene Alben bleiben rot durchgestrichen sichtbar
                eingaben["alben"].basis_setzen(angaben.get("alben", []) + angaben.get("alben_entfernt", []))
            werte["tags"].set(", ".join(angaben["tags"]))
            werte["alben"].set(", ".join(angaben.get("alben", [])))
            for k in ("ort", "bundesland", "land"):
                werte[k].set(angaben[k])

        def geaendert():
            """Schritt 116: Weichen die Felder vom geladenen/gespeicherten Stand ab? (Schritt 299: getippter Tag zählt
            mit). Schritt 365: verglichen mit dem, was dieses Fenster geladen hat - nicht mit der Datei, die inzwischen
            an anderer Stelle geändert sein kann (das prüft extern_geaendert)."""
            if tag_eingabe.feld_var.get().strip() or alben_eingabe.feld_var.get().strip():
                return True
            if not werte["ordner"].get():
                return False
            basis = stand["datei"] if stand_gilt() else ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get())
            tags = [t.strip().lower() for t in werte["tags"].get().split(",") if t.strip()]
            alben = [t.strip().lower() for t in werte["alben"].get().split(",") if t.strip()]
            return _norm({"tags": tags, "alben": alben, **{k: werte[k].get() for k in ("ort", "bundesland", "land")}}) \
                != _norm(basis)

        def extern_geaendert():
            """Schritt 365: Hat jemand anderes (Tag-Editor: Album umbenennen, ein zweites Fenster) die Datei seit dem
            Laden geändert?"""
            o = werte["ordner"].get()
            return bool(o) and os.path.isdir(o) and stand_gilt() and \
                _norm(ft_ordnerangaben.ordner_angaben_lesen(o)) != _norm(stand["datei"])

        def extern_pruefen(_=None):
            """Schritt 365: Datei anderswo geändert und hier nichts geändert -> still neu laden (Felder, Liste, Baum)."""
            try:
                if not d.winfo_exists() or geaendert():
                    return
                # Schritt 402: auch, wenn ein Lauf inzwischen die herausgenommenen Alben erledigt hat (rote Chips weg)
                weg_neu = stand_gilt() and stand["datei"].get("alben_entfernt", []) != \
                    ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get()).get("alben_entfernt", [])
                if not extern_geaendert() and not weg_neu:
                    return
                laden()
                ordner_zeigen()
                liste_fuellen()
                markieren()
                baum_auffrischen()
                speichern_knopf_zeigen()
            except (NameError, tk.TclError):
                pass

        def angaben_text(a):
            teile = ([_se_text("dialog", "liste_zeile", "tags") + " " + ", ".join(a["tags"])] if a.get("tags") else []) + \
                ([_se_text("dialog", "liste_zeile", "alben") + " " + ", ".join(ft_alben.album_anzeige_lang(k)
                                                                              for k in a["alben"])] if a.get("alben") else []) + \
                ([_se_text("dialog", "liste_zeile", "ort") + " " + ft_ordnerangaben.ordner_angaben_ort_text(a)]
                 if ft_ordnerangaben.ordner_angaben_ort(a) else [])
            return " · ".join(teile) or _se_text("dialog", "extern", "keine")

        def weiter_trotz_aenderung():
            """Ungespeicherte Eingaben: fragen, ob gespeichert werden soll. False = abbrechen (nichts tun)."""
            if not geaendert():
                return True
            # Schritt 404 (Nutzer-Bild 16.12.2026): im Stil der Rückfragen, Knöpfe mit Verb statt der Windows-Meldung „Ja/Nein“
            o = werte["ordner"].get()
            antwort = gui_dialoge.dreifach_frage(
                d, _se_text("dialog", "nicht_gespeichert", "kopf"),
                [("ordner", (gui_texte.kurzer_pfad(o), o)), ("ansehen", _se_text("dialog", "nicht_gespeichert", "text"))],
                _se_text("dialog", "speichern"), _se_text("dialog", "nicht_gespeichert", "verwerfen"),
                farbe=S.TEXT, symbol="ampel_gelb")
            if antwort is None:
                return False
            if antwort:
                # Schritt 321 (Code-Prüfung): scheitert das Speichern (Datei gesperrt, Ordner fehlt), bleiben Fenster und
                # Eingaben stehen - vorher ging es trotz Fehlermeldung weiter und das Getippte war verloren
                return speichern()
            return True

        def waehlen():
            if not weiter_trotz_aenderung():
                return
            neu = filedialog.askdirectory(parent=d, initialdir=werte["ordner"].get(), title=_se_text("dialog", "ordner_waehlen"))
            if neu:
                werte["ordner"].set(os.path.normpath(neu))
                laden()
                markieren()
        # Ordner: blaues Symbol + Name fett, voller Pfad klein darunter (Designregel 9), rechts „Durchsuchen …“
        oz = tk.Frame(r, bg=S.KARTE)
        oz.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, S.px(12)))
        self._oa_ordner_bild = S.ordner_symbol()
        tk.Label(oz, image=self._oa_ordner_bild, bg=S.KARTE).pack(side="left", anchor="n", pady=(S.px(3), 0))
        oname = tk.Frame(oz, bg=S.KARTE)
        oname.pack(side="left", fill="x", expand=True, padx=(S.px(8), S.px(8)))
        ordner_name = tk.Label(oname, text="", font=(S.SCHRIFT, 11, "bold"), fg=S.TEXT, bg=S.KARTE, anchor="w")
        ordner_name.pack(anchor="w")
        ordner_pfad = tk.Label(oname, text="", font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE, anchor="w")
        ordner_pfad.pack(anchor="w")
        ordner_geerbt = tk.Label(oname, text="", font=(S.SCHRIFT, 9), fg=S.AKZENT_DUNKEL, bg=S.KARTE, anchor="w",
                                 justify="left", wraplength=S.px(420))
        ordner_geerbt.pack(anchor="w", pady=(S.px(4), 0))
        eingaben = {}                    # Schritt 337: das Feld „Alben“ entsteht erst weiter unten

        def ordner_zeigen(*_):
            o = werte["ordner"].get()
            ordner_name.configure(text=os.path.basename(o.rstrip("\\/")) or o)
            ordner_pfad.configure(text=o)
            # Was der Ordner von weiter oben erbt (wie im Tag-Editor) - ein Unterordner kann eigene Angaben haben
            geerbt = []
            if o and os.path.isdir(o):
                ft_ordnerangaben.ordner_angaben_cache_leeren()
                w = ft_ordnerangaben.ordner_angaben_fuer_foto(os.path.join(o, "x.jpg"))
                eigen = os.path.normcase(os.path.abspath(o))
                if w.get("tags") and w.get("quelle_tags") and os.path.normcase(w["quelle_tags"]) != eigen:
                    geerbt.append(_se_text("dialog", "geerbt_tags", tags=", ".join(w["tags"]),
                                           ordner=os.path.basename(w["quelle_tags"])))
                if ft_ordnerangaben.ordner_angaben_ort(w) and w.get("quelle_ort") \
                        and os.path.normcase(w["quelle_ort"]) != eigen:
                    geerbt.append(_se_text("dialog", "geerbt_ort", ort=ft_ordnerangaben.ordner_angaben_ort_text(w),
                                           ordner=os.path.basename(w["quelle_ort"])))
                # Schritt 337: geerbte Alben als umrandete Chips im Feld „Alben“ (statt in dieser Zeile)
                alben_geerbt = [(ft_alben.album_anzeige_lang(n), os.path.basename(q))
                                for n, q in zip(w.get("alben", []), w.get("quelle_alben", []))
                                if os.path.normcase(q) != eigen]
            else:
                alben_geerbt = []
            if "alben" in eingaben:
                eingaben["alben"].geerbt_setzen(alben_geerbt)
            ordner_geerbt.configure(text=_se_text("dialog", "geerbt", liste="; ".join(geerbt)) if geerbt else "")
        werte["ordner"].trace_add("write", ordner_zeigen)
        ordner_zeigen()

        # ---------- Ordnerbaum (wie im Tag-Editor: Unterordner erst beim Aufklappen lesen)
        def baum_text(p, name):
            # Schritt 355 (Nutzer 13.12.2026: „passt nicht zu unserem Ampelsystem wie im Tag-Editor“): kein „●“ mehr
            # im Namen - der Punkt in Ampelfarbe steht im Ordnersymbol (gui_stil.ordner_symbol_stand)
            return name

        def unter_einfuegen(k):
            if not k or k not in pfad_von:
                return
            for c in baum.get_children(k):
                if baum.item(c, "text") == "…":
                    baum.delete(c)
            if baum.get_children(k):
                return
            try:
                namen = sorted((n for n in os.listdir(pfad_von[k]) if os.path.isdir(os.path.join(pfad_von[k], n))
                                and not n.startswith((".", "_", "$RECYCLE", "System Volume Information"))), key=str.lower)
            except OSError:
                namen = []
            for n in namen:
                p = os.path.join(pfad_von[k], n)
                c = baum.insert(k, "end", text=baum_text(p, n), image=S.ordner_symbol_stand(p) or "")
                pfad_von[c] = p
                try:
                    if any(os.path.isdir(os.path.join(p, x)) for x in os.listdir(p)):
                        baum.insert(c, "end", text="…")
                except OSError:
                    pass

        def baum_fuellen():
            baum.delete(*baum.get_children())
            pfad_von.clear()
            basis = basis_merk[0]
            if not basis or not os.path.isdir(basis):
                return
            w = baum.insert("", "end", text=baum_text(basis, os.path.basename(basis.rstrip("\\/")) or basis), open=True,
                            image=S.ordner_symbol_stand(basis) or "")
            pfad_von[w] = basis
            unter_einfuegen(w)
            baum.selection_set(w)
            baum.focus(w)

        def baum_auffrischen():
            for k, p in list(pfad_von.items()):
                try:
                    baum.item(k, text=baum_text(p, os.path.basename(p.rstrip("\\/")) or p),
                              image=S.ordner_symbol_stand(p) or "")
                except tk.TclError:
                    pass
        def baum_und_liste_auffrischen():                 # Schritt 359: Punkte auch in der Liste rechts
            # Schritt 425 (Code-Durchsicht): Fenster schon zu - nichts tun. Seit Schritt 402 ruft jede fertige Aufgabe
            # hier auf; die Liste durchsuchte dann jedes Mal den ganzen Bilderordner im Vordergrund
            try:
                if not d.winfo_exists():
                    return
            except tk.TclError:
                return
            baum_auffrischen()
            try:
                liste_fuellen()
                markieren()
            except (NameError, tk.TclError):
                pass
            extern_pruefen()                              # Schritt 365: anderswo geändert -> neu laden
        self.ordner_angaben_baum_auffrischen = baum_und_liste_auffrischen   # Schritt 355: auch vom Tag-Editor aus

        def baum_zeigen(o):
            """Knoten des Ordners markieren, soweit er schon im Baum steht (Klick in die Liste rechts)."""
            ziel = os.path.normcase(os.path.normpath(o))
            for k, p in pfad_von.items():
                if os.path.normcase(os.path.normpath(p)) == ziel:
                    baum.selection_set(k)
                    baum.see(k)
                    return

        def baum_gewaehlt(_=None):
            sel = baum.selection()
            if not sel or sel[0] not in pfad_von:
                return
            p = pfad_von[sel[0]]
            if os.path.normcase(os.path.normpath(p)) == os.path.normcase(os.path.normpath(werte["ordner"].get() or ".")):
                return
            if not weiter_trotz_aenderung():
                baum_zeigen(werte["ordner"].get())             # zurück auf den bisherigen Ordner
                return
            werte["ordner"].set(p)
            laden()
            markieren()
        baum.bind("<<TreeviewOpen>>", lambda e: unter_einfuegen(baum.focus()))
        baum.bind("<<TreeviewSelect>>", baum_gewaehlt)
        # Feste Tags: ✎ + Chips mit × und hellblaues Feld für neue (Schritt 299/304)
        tk.Label(r, text="✎ " + _se_text("dialog", "tags_titel"), font=(S.SCHRIFT, 10, "bold"), fg=S.AKZENT_DUNKEL,
                 bg=S.KARTE).grid(row=2, column=0, columnspan=3, sticky="w")
        def umbenennen_in(eingabe, art):
            """Schritt 368 (Nutzer 13.12.2026: „Ordner-Angaben umbenennen muss es auch geben“): Doppelklick auf einen
            eigenen Chip - neuer Name im Fenster im Programmstil; der alte bleibt bis zum Speichern rot durchgestrichen,
            „In die Fotos schreiben …“ nimmt ihn dann aus den Fotos und schreibt den neuen (Schritte 357/358)."""
            def frage(alt):
                if art == "alben":
                    def pruefen(text):
                        n = ft_alben.album_schluessel(text)
                        return n if n and n.lower() != alt.lower() else None
                    anzeige = ft_alben.album_anzeige_lang(alt)
                else:
                    def pruefen(text):
                        n = " ".join(str(text).split()).strip(", ")
                        return n if n and "," not in n and n.lower() != alt.lower() else None
                    anzeige = alt
                kopf = _se_text("dialog", "umbenennen", "kopf_alben") if art == "alben" else \
                    _se_text("dialog", "umbenennen", "kopf_tags")
                neu = gui_stil.namen_fragen(d, kopf,
                                            _se_text("dialog", "umbenennen", "bisher", name=anzeige),
                                            _se_text("dialog", "umbenennen", "neu"), anzeige,
                                            _se_text("dialog", "umbenennen", "weiter"), pruefen)
                if not neu:
                    return
                liste = []
                for k in eingabe.tags():
                    if art == "alben":
                        m = ft_alben.album_umbenannt(k, alt, neu)
                        k = m if m is not None else k
                    elif k.lower() == alt.lower():
                        k = neu
                    if k.lower() not in {x.lower() for x in liste}:
                        liste.append(k)
                eingabe.var.set(", ".join(liste))
            return frage
        tag_eingabe = gui_stil.TagEingabe(r, werte["tags"], grund=S.KARTE,
                                          umbenennen=lambda alt: umbenennen_in(tag_eingabe, "tags")(alt))
        tag_eingabe.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(S.px(4), S.px(12)))
        # Schritt 329: Alben des Ordners (gelten auch für alle Unterordner, „Album/Name“ in jedem Foto)
        l = tk.Label(r, text="✎ " + _se_text("dialog", "alben_titel"), font=(S.SCHRIFT, 10, "bold"), fg=S.AKZENT_DUNKEL,
                     bg=S.KARTE)
        l.grid(row=4, column=0, columnspan=3, sticky="w")
        gui_dialoge.Hinweis(l, _se_text("dialog", "alben_hinweis"))
        alben_eingabe = gui_stil.TagEingabe(r, werte["alben"], grund=S.KARTE,
                                            umbenennen=lambda alt: umbenennen_in(alben_eingabe, "alben")(alt))
        alben_eingabe.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(S.px(4), S.px(12)))
        eingaben["alben"] = alben_eingabe
        eingaben["tags"] = tag_eingabe                   # Schritt 357
        if geladen["angaben"]:
            tag_eingabe.basis_setzen(geladen["angaben"]["tags"])
            alben_eingabe.basis_setzen(geladen["angaben"].get("alben", []) + geladen["angaben"].get("alben_entfernt", []))
        ordner_zeigen()
        # Ort: nur für Fotos ohne GPS
        tk.Label(r, text="✎ " + _se_text("dialog", "ort_titel"), font=(S.SCHRIFT, 10, "bold"), fg=S.AKZENT_DUNKEL,
                 bg=S.KARTE).grid(row=6, column=0, columnspan=3, sticky="w", pady=(0, S.px(4)))
        for z, k in enumerate(("ort", "bundesland", "land"), 7):
            tk.Label(r, text=_se_text("dialog", "felder", k), font=(S.SCHRIFT, 9), fg=S.TEXT,
                     bg=S.KARTE).grid(row=z, column=0, sticky="w", pady=2)
            ttk.Entry(r, textvariable=werte[k], style="Eingabe.TEntry").grid(row=z, column=1, columnspan=2,
                                                                             sticky="ew", padx=(S.px(8), 0), pady=2)
        # rechts: gespeicherte Angaben (exportselection=False: die Markierung bleibt beim Tippen, Schritt 116)
        tk.Label(karte_r.innen, text=_se_text("dialog", "liste_hinweis"), font=(S.SCHRIFT, 9), fg=S.GRAU,
                 bg=S.KARTE).pack(anchor="w", pady=(0, S.px(4)))
        # Schritt 359 (Nutzer-Bild 13.12.2026: „Hier rechts wird es unübersichtlich“): Blöcke statt Textzeilen
        lrahmen = OrdnerAngabenListe(karte_r.innen, bei_auswahl=lambda i: gewaehlt())
        lrahmen.pack(fill="both", expand=True)
        liste = lrahmen
        eintraege = []

        def liste_fuellen():
            eintraege.clear()
            basis = basis_merk[0]
            bloecke = []
            for o, ang in (ft_ordnerangaben.ordner_angaben_liste(basis) if basis and os.path.isdir(basis) else []):
                innen = os.path.normcase(o).startswith(os.path.normcase(basis))
                rel = os.path.relpath(o, basis) if innen else o
                bloecke.append({
                    "pfad": o, "tiefe": 0 if rel == "." or not innen else len(rel.replace("\\", "/").split("/")),
                    "name": os.path.basename(o.rstrip("\\/")) or o,
                    "zusatz": " ".join(([_se_text("dialog", "bilderordner")] if rel == "." else [])
                                         + ([_se_text("dialog", "unlesbar")] if ang.get("unlesbar") else [])),   # 425
                    "tags": list(ang["tags"]), "alben": [ft_alben.album_anzeige_lang(k) for k in ang.get("alben", [])],
                    "entfernt": [ft_alben.album_anzeige_lang(k) for k in ang.get("alben_entfernt", [])],   # Schritt 369
                    "ort": ft_ordnerangaben.ordner_angaben_ort_text(ang) if ft_ordnerangaben.ordner_angaben_ort(ang)
                    else ""})
                eintraege.append(o)
            liste.fuellen(bloecke, _se_text("dialog", "liste_leer"))   # Schritt 304: leer sagt, dass nichts da ist

        def markieren():
            """Den Ordner der Felder in der Liste markieren (falls er dort steht) und „Entfernen“ danach schalten."""
            liste.selection_clear(0, "end")
            gesucht = os.path.normcase(os.path.normpath(werte["ordner"].get()))
            for i, o in enumerate(eintraege):
                if os.path.normcase(os.path.normpath(o)) == gesucht:
                    liste.selection_set(i)
                    liste.see(i)
            knopf_schalten()

        def knopf_schalten():
            b_entfernen.configure(state="normal" if liste.curselection() else "disabled")

        def gewaehlt(_=None):
            sel = liste.curselection()
            if sel and os.path.normcase(eintraege[sel[0]]) != os.path.normcase(werte["ordner"].get()):
                if not weiter_trotz_aenderung():
                    markieren()                                 # Auswahl zurück auf den bisherigen Ordner
                    return
                werte["ordner"].set(eintraege[sel[0]])
                laden()
                baum_zeigen(eintraege[sel[0]])
            knopf_schalten()

        def speichern():
            """True = gespeichert, False = nicht (Fehler, abgebrochen), "uebernommen" = die Datei war anderswo geändert und
            ihr Stand gilt jetzt auch hier; die Eingaben sind verworfen (Schritt 425)."""
            tag_eingabe.uebernehmen()                   # Schritt 299: noch getippter Tag kommt mit
            alben_eingabe.uebernehmen()
            if not os.path.isdir(werte["ordner"].get()):
                messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "bilderordner_fehlt"), parent=d)
                return False
            if extern_geaendert():                       # Schritt 365: nie still überschreiben, was anderswo geändert wurde
                o = werte["ordner"].get()
                jetzt = ft_ordnerangaben.ordner_angaben_lesen(o)
                wahl = gui_dialoge.dreifach_frage(
                    d, _se_text("dialog", "extern", "kopf"),
                    [("ordner", (os.path.basename(o.rstrip("\\/")) or o, o)),
                     ("ansehen", _se_text("dialog", "extern", "jetzt", angaben=angaben_text(jetzt))),
                     ("info", _se_text("dialog", "extern", "hier"))],
                    _se_text("dialog", "extern", "uebernehmen"), _se_text("dialog", "extern", "ueberschreiben"),
                    farbe=S.TEXT, symbol="ampel_gelb")
                if wahl is None:
                    return False
                if wahl:                                 # gespeicherten Stand übernehmen, eigene Eingaben verwerfen
                    tag_eingabe.feld_var.set("")
                    alben_eingabe.feld_var.set("")
                    laden()
                    ordner_zeigen()
                    liste_fuellen()
                    markieren()
                    baum_auffrischen()
                    return "uebernommen"
            # Schritt 358: was bis jetzt gespeichert war, für „In die Fotos schreiben …“ merken (Herausnehmen)
            geladen["angaben"] = ft_tageditor.editor_oa_vereint(
                geladen["angaben"], ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get()))
            try:
                ft_ordnerangaben.ordner_angaben_speichern(werte["ordner"].get(), werte["tags"].get(),
                                                         werte["ort"].get(), werte["bundesland"].get(),
                                                         werte["land"].get(), alben=werte["alben"].get())
            except OSError as e:
                messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "speichern_fehler", fehler=e), parent=d)
                return False
            stand["datei"] = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get())   # Schritt 365
            stand["ordner"] = werte["ordner"].get()
            ft_ordnerangaben.ordner_angaben_stand_leeren(werte["ordner"].get())   # Schritt 352/355: neu bewerten
            if hasattr(self, "pruefung_veraltet"):                 # Schritt 430: „Ordner prüfen“ kennt den Ort noch nicht
                self.pruefung_veraltet()
            tag_eingabe.basis_setzen(tag_eingabe.tags())           # Schritt 357: gespeichert - Rotes verschwindet
            alben_eingabe.basis_setzen(alben_eingabe.tags() + stand["datei"].get("alben_entfernt", []))   # Schritt 369
            # Schritt 373 (Nutzer-Bild 13.12.2026: „Ich habe schon gespeichert, aber der Button ist noch aktiv“): Knöpfe
            # gleich nachziehen - seit Schritt 365 vergleicht „geändert“ mit dem gemerkten Stand, der erst hier neu ist;
            # die Felder selbst ändern sich beim Speichern nicht, also stieß keine Eingabe das Nachziehen an
            d.after_idle(speichern_knopf_zeigen)
            liste_fuellen()
            markieren()
            baum_auffrischen()
            ordner_zeigen()
            if hasattr(self, "workflow_stand_pruefen"):          # Schritt 375: zählt auch die Anzeige neben dem Knopf          # Schritt 308: ✓ bei „Ordner-Angaben“
                self.workflow_stand_pruefen()
            t = getattr(self, "tageditor_fenster", None)        # Schritt 342: Anzeige im Tag-Editor auffrischen
            try:
                if t and not t.geschlossen and t.fenster.winfo_exists():
                    t.oa_laden()
            except (tk.TclError, AttributeError):
                pass
            return True

        def entfernen():
            sel = liste.curselection()
            if not sel:
                return
            o = eintraege[sel[0]]
            if not messagebox.askyesno(gui_einstellungen.TITEL,
                                       _se_text("dialog", "entfernen_frage", ordner=os.path.basename(o) or o), parent=d):
                return
            werte["ordner"].set(o)
            for k in ("tags", "ort", "bundesland", "land", "alben"):
                werte[k].set("")
            speichern()

        kn = tk.Frame(r, bg=S.KARTE)
        kn.grid(row=10, column=0, columnspan=3, sticky="w", pady=(S.px(14), 0))
        b_speichern = ttk.Button(kn, text=_se_text("dialog", "speichern"), style="Primaer.TButton")
        b_speichern.pack(side="left")
        # Schritt 342 (Nutzer 13.12.2026): die Ordner-Angaben werden nur noch hier bearbeitet - auch „in die Fotos
        # schreiben“ (vorher im Tag-Editor „In alle Fotos …“)
        b_fotos = ttk.Button(kn, text=_se_text("dialog", "fotos", "text"))
        b_fotos.pack(side="left", padx=(S.px(8), 0))
        gui_dialoge.Hinweis(b_fotos, _se_text("dialog", "fotos", "hinweis"))
        b_fotos_abbrechen = S.Knopf(kn, ft_sprache.text("allgemein", "abbrechen"), None, art="leise", grund=S.KARTE)
        fotos_status = tk.Label(r, text="", font=(S.SCHRIFT, 9, "bold"), fg=S.AKZENT_DUNKEL, bg=S.KARTE, anchor="w",
                                justify="left", wraplength=S.px(520))
        fotos_status.grid(row=11, column=0, columnspan=3, sticky="w", pady=(S.px(6), 0))

        def speichern_knopf_zeigen(*_):
            """Schritt 338 (Nutzer 13.12.2026: Knöpfe heben eine mögliche Aktion hervor, ohne Änderung ausgegraut).
            Schritt 342: „In die Fotos schreiben …“ nur, wenn für den Ordner etwas gilt (eigen oder geerbt)."""
            try:
                if fotos_ctx.get("liest"):
                    return
                an = geaendert()
                b_speichern.configure(state="normal" if an else "disabled", style="Primaer.TButton" if an else "TButton")
                o = werte["ordner"].get()
                gilt = bool(werte["tags"].get().strip() or werte["alben"].get().strip()
                            or tag_eingabe.feld_var.get().strip() or alben_eingabe.feld_var.get().strip()
                            or any(werte[k].get().strip() for k in ("ort", "bundesland", "land")))
                if not gilt and o and os.path.isdir(o):
                    w = ft_ordnerangaben.ordner_angaben_fuer_foto(os.path.join(o, "x.jpg"))
                    gilt = bool(w.get("tags") or w.get("alben") or ft_ordnerangaben.ordner_angaben_ort(w)
                                or ft_ordnerangaben.ordner_angaben_lesen(o).get("alben_entfernt"))     # Schritt 369
                # Schritt 374 (Knopf-Regel): stehen die gespeicherten Angaben schon in allen Fotos (grüner Punkt,
                # z. B. gleich nach „In die Fotos schreiben …“) und ist nichts geändert oder herauszunehmen, gibt es
                # nichts zu schreiben - grau. Nicht geprüft (grauer Punkt) oder gelb: bedienbar.
                if gilt and not an and o and ft_ordnerangaben.ordner_angaben_stand(o) is True \
                        and not ft_ordnerangaben.ordner_angaben_lesen(o).get("alben_entfernt"):
                    gilt = False
                b_fotos.configure(state="normal" if gilt else "disabled")
            except tk.TclError:
                pass
        fotos_ctx = {"d": d, "werte": werte, "eingaben": (tag_eingabe, alben_eingabe), "geaendert": geaendert,
                     "speichern": speichern, "status": fotos_status, "knoepfe": (b_speichern, b_fotos),
                     "abbrechen": b_fotos_abbrechen, "zeigen": speichern_knopf_zeigen, "geladen": geladen,
                     "extern_pruefen": extern_pruefen,
                     "neu_laden": lambda: (laden(), ordner_zeigen(), liste_fuellen(), markieren(), baum_auffrischen(),
                                           speichern_knopf_zeigen())}

        def speichern_klick():
            """Schritt 339/342: nach dem Speichern fragen „Gilt ab dem nächsten Lauf. Jetzt schon in die Fotos schreiben?“"""
            if speichern() is not True:
                return
            sicherung, farbe = gui_dialoge.sicherung_teil(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
            entfernt = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get()).get("alben_entfernt", [])
            if entfernt:
                # Schritt 369 (Nutzer 13.12.2026: „So funktioniert es nicht.“): ausdrücklich sagen, dass das Album noch
                # in den Fotos stehen kann - jetzt herausnehmen oder beim nächsten Lauf. Schritt 392: ohne zu behaupten,
                # dass es dort steht (nach „Rückgängig“ stimmte das nicht; die Fotos sind hier nicht gelesen)
                if gui_dialoge.rueckfrage(d, _se_text("dialog", "schreiben", "gespeichert_kopf"),
                                          [("ansehen", _se_text("dialog", "schreiben", "entfernt_noch", liste=", ".join(
                                              ft_alben.album_anzeige_lang(k) for k in entfernt))),
                                           ("info", _se_text("dialog", "schreiben", "entfernt_lauf")), ("klein", sicherung)],
                                          _se_text("dialog", "schreiben", "entfernt_jetzt"),
                                          nein=_se_text("dialog", "schreiben", "entfernt_spaeter"),
                                          farbe=S.TEXT, symbol="ampel_gelb"):
                    self.ordner_angaben_in_fotos(fotos_ctx, nach_speichern=True)
                return
            if gui_dialoge.rueckfrage(d, _se_text("dialog", "schreiben", "gespeichert_kopf"),
                                      [("ok", _se_text("dialog", "schreiben", "gilt_ab")),
                                       ("info", _se_text("dialog", "schreiben", "jetzt")), ("klein", sicherung)],
                                      _se_text("dialog", "fotos", "text"), nein=_se_text("dialog", "schreiben", "spaeter"),
                                      farbe=farbe):
                self.ordner_angaben_in_fotos(fotos_ctx, nach_speichern=True)
        b_speichern.configure(command=speichern_klick)
        b_fotos.configure(command=lambda: self.ordner_angaben_in_fotos(fotos_ctx))
        for _v in list(werte.values()) + [tag_eingabe.feld_var, alben_eingabe.feld_var]:
            _v.trace_add("write", lambda *_: d.after_idle(speichern_knopf_zeigen))
        speichern_knopf_zeigen()
        b_entfernen = ttk.Button(karte_r.innen, text=_se_text("dialog", "entfernen"), command=entfernen,
                                 state="disabled", style="Gefahr.TButton")
        b_entfernen.pack(side="bottom", anchor="w", pady=(S.px(8), 0), before=lrahmen)   # nie abgeschnitten
        gui_dialoge.Hinweis(b_entfernen, _se_text("dialog", "entfernen_hinweis"))
        self.ordner_angaben_knoepfe = {"entfernen": b_entfernen, "speichern": speichern, "liste": liste,
                                       "geaendert": geaendert, "laden": laden, "liste_fuellen": liste_fuellen,
                                       "markieren": markieren, "weiter": weiter_trotz_aenderung,
                                       "basis": basis_merk, "baum_fuellen": baum_fuellen,   # Fenster und Tests
                                       "baum_zeigen": baum_zeigen, "in_fotos": fotos_ctx}       # Schritt 342

        def schliessen(_=None):
            if weiter_trotz_aenderung():
                d.destroy()
                zurueck = getattr(self, "ordner_angaben_zurueck", None)
                self.ordner_angaben_zurueck = None
                if isinstance(zurueck, tuple) and zurueck[0] and os.path.isdir(zurueck[0]):
                    # Schritt 345/366: der Tag-Editor wurde dafür geschlossen - wieder öffnen, beim selben Ordner
                    f = self.tageditor_oeffnen(ordner=zurueck[0])
                    if f is not None and zurueck[1]:
                        self.root.after(300, lambda: f.ordner_ansteuern(zurueck[1]))
                    return
                gui_dialoge.hauptfenster_zeigen(self)               # Schritt 309: zurück zum Hauptfenster
        S.Knopf(kopf_rechts, _se_text("dialog", "schliessen"), schliessen).pack(side="right")
        d.bind("<Escape>", schliessen)
        d.protocol("WM_DELETE_WINDOW", schliessen)
        # Schritt 365: kommt das Fenster wieder nach vorne, nachsehen, ob die Datei anderswo geändert wurde
        d.bind("<FocusIn>", lambda e: e.widget is d and d.after_idle(extern_pruefen), add="+")
        f = max(1.0, d.winfo_fpixels("1i") / 96)
        d.minsize(int(900 * f), int(520 * f))
        gui_dialoge.ueber_hauptfenster(d, self.root, min(int(1400 * f), d.winfo_screenwidth() - 60),
                                       min(int(820 * f), d.winfo_screenheight() - 100))      # Schritt 309
        d.deiconify()

    def baue_reiter_metadaten(self, seite, werte):
        """Unterreiter „Metadaten“ (Schritt 152, Gliederung wie im Prototyp)."""
        g = self.gruppe(seite, _se_text("gruppen", "vorhandene"), 0, 0)
        for z, k in enumerate(("KI_TAGS_ERSETZEN", "KI_BESCHREIBUNG_ERSETZEN", "ALTE_CSV_AUSWERTEN",
                               "MARKER_OHNE_PROTOKOLL_ALS_KI")):
            self.feld(g, k, z, werte)
        g = self.gruppe(seite, _se_text("gruppen", "datei"), 0, 1)
        for z, k in enumerate(("IPTC_NORMGERECHT",)):     # Schritt 286/287: Dateidatum und Unverändertes sind feste Regeln
            self.feld(g, k, z, werte, beschriftung=_se_text("beschriftung", "iptc")
                      if k == "IPTC_NORMGERECHT" else None)
        # CSV-Bericht hier statt in einer eigenen Karte (Platz für „digiKam“, Nutzer 27.11.2026: „ohne scrollen“);
        # die Dateinamen stehen im Hinweis
        self.feld(g, "CSV_EXPORTIEREN", 1, werte)
        g.rowconfigure(2, weight=1)
        # eigener, rot hervorgehobener Rahmen: ersetzt auch eigene Tags (Schritt 124)
        g = self.gruppe(seite, _se_text("gruppen", "alle_tags"), 1, "voll")
        self.feld(g, "ALLE_TAGS_ERSETZEN", 0, werte)
        # Umbau-Schritt 4: Text je nach Sicherungsordner (_alle_tags_hinweis_zeigen); Klick führt zu „Sicherungen“
        self.alle_tags_hinweis = ttk.Label(g, text="", foreground=gui_stil.GRAU, justify="left")
        self.alle_tags_hinweis.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.umbruch_folgt(self.alle_tags_hinweis, mindest=420)   # Schritt 278: langer Tipp bestimmte die Mindestbreite
        self.alle_tags_hinweis.bind("<Button-1>", lambda e: None if self._sicherungsordner_gesetzt()
                                    else self.zeige_seite("sicherungen"))
        # digiKam (vorher unter „Schlagwörter“): bestimmt, wie die Tags geschrieben werden - in EINER Zeile
        g = self.gruppe(seite, _se_text("gruppen", "hierarchie"), 2, "voll")   # Doku-Runde 201: allgemeiner (vorher „digiKam“)
        dz = ttk.Frame(g)
        dz.grid(row=0, column=0, columnspan=3, sticky="w")
        self.kurzfeld(dz, "DIGIKAM_TAGSLIST_ERGAENZEN", werte)
        ttk.Label(dz, text="").pack(side="left", padx=gui_stil.px(8))
        self.kurzfeld(dz, "DIGIKAM_KI_ELTERNTAG", werte, _se_text("beschriftung", "elterntag"), breite=14)
        self.kurzfeld(dz, "DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN", werte)

    def baue_reiter_schlagwoerter(self, seite, werte):
        """Unterreiter „Schlagwörter“: nur die Nachbearbeitung der KI-Tags (Schritt 152; was die KI erfährt, steht
        jetzt unter „KI & Kontext“)."""
        g = self.gruppe(seite, _se_text("gruppen", "anzahl"), 0, 0)
        az = ttk.Frame(g)
        az.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.kurzfeld(az, "KI_MIN_TAGS", werte, _se_text("beschriftung", "mindestens"), breite=4)
        self.kurzfeld(az, "TAG_ANZAHL", werte, _se_text("beschriftung", "gewuenscht"), breite=6)
        self.kurzfeld(az, "KI_MAX_TAGS", werte, _se_text("beschriftung", "hoechstens"), breite=4)
        self.feld(g, "BESTAND_ANGLEICHEN", 1, werte)
        self.feld(g, "OBERBEGRIFFE_WEGLASSEN", 2, werte)
        self.feld(g, "ANLASS_AUS_ORDNER", 3, werte)
        g = self.gruppe(seite, _se_text("gruppen", "pruefung"), 0, 1)
        for z, k in enumerate(("RECHTSCHREIBPRUEFUNG", "UNBEKANNTE_TAGS_WEGLASSEN", "VERWANDTSCHAFT_ERLAUBEN",
                               "UNERWUENSCHTE_AUS_VORHANDENEN", "SYNONYME_AUF_VORHANDENE")):
            self.feld(g, k, z, werte)

        # Die drei eigenen Listen NEBENEINANDER (Nutzer 27.11.2026: „ohne scrollen“, „nebeneinander!“), Beschriftung
        # jeweils darüber; die Schutzliste (Schritt 140) gehört als eigene Liste mit in diese Karte
        g = self.gruppe(seite, _se_text("gruppen", "listen"), 1, "voll")
        g.columnconfigure(1, weight=0)
        for sp in range(3):
            g.columnconfigure(sp, weight=1, uniform="listen")
        self.feld_oben(g, "UNERWUENSCHTE_TAGS", 0, werte, spalte=0, beschriftung=_se_text("beschriftung", "unerwuenschte"))
        self.feld_oben(g, "TAG_SYNONYME", 0, werte, spalte=1, beschriftung=_se_text("beschriftung", "synonyme"))
        self.vars["SCHUTZLISTE_AKTIV"] = tk.BooleanVar(value=werte["SCHUTZLISTE_AKTIV"])
        schutz = ttk.Checkbutton(g, text=_se_text("beschriftung", "schutzliste"), variable=self.vars["SCHUTZLISTE_AKTIV"])
        gui_dialoge.Hinweis(schutz, next(f[3] for f in gui_einstellungen.FELDER if f[0] == "SCHUTZLISTE_AKTIV"))
        self._merke_feld("SCHUTZLISTE_AKTIV", [schutz])
        self.feld_oben(g, "GESCHUETZTE_TAGS", 0, werte, spalte=2, kopf=schutz)
        for sp in (0, 1):                                    # Abstand zwischen den drei Feldern
            for w in g.grid_slaves(column=sp):
                w.grid_configure(padx=(0, gui_stil.px(10)))
        # Schritt 267 (Nutzer 05.12.2026): unter JEDEM der drei Felder „Datei öffnen“ (die passende Bibliotheksdatei im
        # Texteditor) und „In Bibliothek übernehmen“ (Schritt 80: Synonyme, Umbau-Schritt 4: geschützte, jetzt auch die
        # unerwünschten Tags) - alle drei Felder gleich, rechtsbündig (Nutzer 28.11.2026: „das sollte gleich sein“).
        # „Bibliotheken: … [Bibliotheken öffnen]“ (Ordner, für Marken, Synonyme, Bekannte Wörter …) darunter über
        # die ganze Breite.
        for sp, art, befehl, hilfe, name in (
                (0, "unerwuenscht", self.unerwuenschte_in_bibliothek, _se_text("uebernehmen", "unerwuenschte"),
                 "unerwuenschte_knopf"),
                (1, "eigene", self.synonyme_in_bibliothek, _se_text("uebernehmen", "synonyme"), "synonyme_knopf"),
                (2, "geschuetzt", self.geschuetzte_in_bibliothek, _se_text("uebernehmen", "geschuetzte"),
                 "geschuetzte_knopf")):
            self.baue_datei_knoepfe(g, 2, sp, art, befehl, hilfe, rechts_abstand=sp < 2)
            setattr(self, name, self._letzter_uebernehmen)
        # eine eigene Zeile darunter passt in der Startgröße nicht (Test „ohne Rollbalken“) - deshalb rechts im Kartentitel
        self.baue_bibliotheks_titel(g, "vokabular")
        # digiKam steht seit 27.11.2026 im Unterreiter „Metadaten“ (bestimmt, wie geschrieben wird)

    def baue_reiter_ki(self, seite, werte):
        """Unterreiter „KI & Kontext“: alles, was die KI erfährt, an EINER Stelle (Schritt 152; vorher auf drei
        Reiter verteilt) + KI-Regeln + Hauptkategorien. Technische Werte stehen unter „Technik & System“."""
        g = self.gruppe(seite, _se_text("gruppen", "ki_erfaehrt"), 0, "voll")
        # Schritt 250: „Sprache der Tags“ steht jetzt rechts in der Reiterzeile (immer sichtbar), nicht mehr hier
        kopf = ttk.Frame(g)
        kopf.grid(row=0, column=0, columnspan=6, sticky="ew", pady=(0, 4))
        erkl = ttk.Label(kopf, text=_se_text("ki_erklaerung"), foreground=gui_stil.GRAU, justify="left")
        erkl.pack(side="left", fill="x", expand=True)
        self.umbruch_folgt(erkl)                       # Schritt 278: bestimmte sonst die Mindestbreite
        self.feld(g, "AUFNAHMEZEIT_AN_KI", 1, werte)
        self.feld(g, "TAGESZEIT_PRUEFEN", 1, werte, spalte=1)
        self.feld(g, "VORHANDENE_TAGS_ALS_KONTEXT", 2, werte)
        self.feld(g, "ORDNERNAME_AN_KI", 2, werte, spalte=1,
                  beschriftung=_se_text("beschriftung", "ordnername"))
        vz = ttk.Frame(g)
        vz.grid(row=3, column=0, columnspan=6, sticky="w")
        self.kurzfeld(vz, "VORHANDENE_TAGS_ALS_VORLAGE", werte)
        ttk.Label(vz, text="     ").pack(side="left")
        self.kurzfeld(vz, "MAX_VORLAGE_TAGS", werte, _se_text("beschriftung", "max_vorlage"), breite=5)
        # Hinweis mit dem Link IM Satz und nur so breit wie der Text (Nutzer 27.11.2026: Link ganz rechts war weit weg
        # vom Text, auf den er sich bezieht)
        # rechts neben „Vorlage-Tags“ (dort war die Zeile frei - spart eine Zeile, „ohne scrollen“)
        hinweis = tk.Frame(g, bg=gui_stil.AKZENT_HELL, padx=gui_stil.px(8), pady=gui_stil.px(3))
        hinweis.grid(row=3, column=3, columnspan=3, sticky="w", pady=2)
        schrift = (gui_stil.SCHRIFT, 9)
        tk.Label(hinweis, text=_se_text("ki_hinweis", "vor"), font=schrift, fg=gui_stil.AKZENT_DUNKEL,
                 bg=gui_stil.AKZENT_HELL, padx=0, pady=0).pack(side="left")
        l = tk.Label(hinweis, text=_se_text("ki_hinweis", "link"), font=schrift + ("underline",), fg=gui_stil.AKZENT,
                     bg=gui_stil.AKZENT_HELL, cursor="hand2", padx=0, pady=0)
        l.pack(side="left")
        l.bind("<Button-1>", lambda e: self.zeige_unter("durchlauf"))
        gui_dialoge.Hinweis(l, _se_text("ki_hinweis", "link_hinweis"))
        self.ki_feste_tags_link = l                                    # für Tests
        tk.Label(hinweis, text=_se_text("ki_hinweis", "nach"), font=schrift, fg=gui_stil.AKZENT_DUNKEL,
                 bg=gui_stil.AKZENT_HELL, padx=0, pady=0).pack(side="left")

        # Regeln und Hauptkategorien NEBENEINANDER (Nutzer 27.11.2026: „nebeneinander!“), Beschriftung darüber
        g = self.gruppe(seite, _se_text("gruppen", "regeln"), 1, 0)
        g.columnconfigure(0, weight=1)
        g.columnconfigure(1, weight=0)
        self.feld_oben(g, "PROMPT_REGELN", 0, werte, beschriftung=_se_text("beschriftung", "eigene_regeln"))
        # Schritt 267 (Nutzer: „Ich erwarte es so“): wie unter „Schlagwörter“ - „Datei öffnen“ + „In Bibliothek
        # übernehmen“ rechtsbündig unter dem Feld, „Bibliotheken: … [Bibliotheken öffnen]“ darunter
        self.baue_datei_knoepfe(g, 2, 0, "ki_regeln", self.regeln_in_bibliothek, _se_text("uebernehmen", "regeln"))
        self.regeln_knopf = self._letzter_uebernehmen
        self.baue_bibliotheks_titel(g, "regeln")
        g = self.gruppe(seite, _se_text("gruppen", "hauptkategorien"), 1, 1)
        g.columnconfigure(0, weight=1)
        g.columnconfigure(1, weight=0)
        g.rowconfigure(1, weight=1)                                    # Feld so hoch wie die Karte daneben
        self.feld_oben(g, "HAUPTKATEGORIEN", 0, werte,
                       beschriftung=_se_text("beschriftung", "hauptkategorien"))

    def _tag_sprache_auswahl(self, eltern, werte):
        """Schritt 236 (Phase 4): Auswahl der Sprache der Tags - gespeichert wird das Kürzel (TAG_SPRACHE), angezeigt
        der Name der Sprache in ihr selbst. Wirkt sofort (Bibliotheken der neuen Sprache), gilt für alle Ordner.
        Schritt 250 (Nutzer 01.12.2026: „zu versteckt“): steht rechts in der Reiterzeile von „Fotos taggen“ - auf jedem
        Unterreiter sichtbar; Wert fett dunkelblau. Folgt sie der Programmsprache, ist die Auswahl gesperrt und ein
        Klick führt zu „Technik & System“."""
        S = gui_stil
        namen = ft_inhalt.namen()
        z = tk.Frame(eltern, bg=S.BG)
        l = tk.Label(z, text=gui_einstellungen.BESCHRIFTUNG["TAG_SPRACHE"] + ":", font=(S.SCHRIFT, 10), fg=S.GRAU,
                     bg=S.BG)
        l.pack(side="left", padx=(0, S.px(6)))
        self.vars["TAG_SPRACHE"] = tk.StringVar(value=werte.get("TAG_SPRACHE") or ft_inhalt.sprache())
        anzeige = tk.StringVar()
        breite = max([len(n) for _, n in namen] + [8]) + 2
        box = ttk.Combobox(z, textvariable=anzeige, values=[n for _, n in namen], state="readonly", width=breite,
                           style="Wert.TCombobox", font=(S.SCHRIFT, 10, "bold"))
        box.pack(side="left")
        # bei „folgt der Programmsprache“: grauer Zusatz, Klick führt zum Häkchen (Technik & System › Programm)
        self.tag_sprache_folgt_info = tk.Label(z, text=_se_text("tag_sprache", "folgt"), font=(S.SCHRIFT, 9, "underline"),
                                               fg=S.GRAU, bg=S.BG, cursor="hand2")
        hilfe = next(f[3] for f in gui_einstellungen.FELDER if f[0] == "TAG_SPRACHE")
        for w in (l, box):
            gui_dialoge.Hinweis(w, hilfe)
        gui_dialoge.Hinweis(self.tag_sprache_folgt_info, _se_text("tag_sprache", "folgt_hinweis"))
        for w in (l, box, self.tag_sprache_folgt_info):
            w.bind("<Button-1>", self._tag_sprache_gesperrt_klick, add="+")
        # bewusst NICHT in feld_widgets: das Ausgrauen je Modus würde die Sperre („folgt“) wieder aufheben; die Sprache
        # der Tags ist eine Einstellung für alle Läufe, nicht für einen Modus

        def zeigen(*_):
            code = self.vars["TAG_SPRACHE"].get()
            anzeige.set(next((n for k, n in namen if k == code), code))

        def gewaehlt(_=None):
            code = next((k for k, n in namen if n == anzeige.get()), None)
            if not code or code == self.vars["TAG_SPRACHE"].get():
                return
            if self.tag_sprache_im_lauf_gesperrt():
                zeigen()                          # Anzeige wieder auf die geltende Sprache
                return
            self.werte()                          # Schritt 239: Felder der bisherigen Sprache merken
            self.vars["TAG_SPRACHE"].set(code)
            self._zeige_sprachfelder(code)        # … und die der neuen Sprache zeigen
            self.tag_sprache_gewechselt(code, anzeige.get())
        self.vars["TAG_SPRACHE"].trace_add("write", zeigen)
        box.bind("<<ComboboxSelected>>", gewaehlt)
        self.tag_sprache_box = box
        self.tag_sprache_gewaehlt = gewaehlt                   # für Tests
        zeigen()
        return z

    def tag_sprache_im_lauf_gesperrt(self):
        """Schritt 254 (Code-Prüfung): während eines Laufs keine andere Tag-Sprache - die restlichen Fotos bekämen sonst
        Anfrage, Bibliotheken und Wörterbuch der neuen Sprache, aber die Felder der alten. True = gesperrt (Hinweis)."""
        lauf = getattr(self, "lauf", None)
        if lauf is not None and lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _se_text("tag_sprache", "waehrend_lauf"))
            return True
        return False

    def tag_sprache_folgt(self):
        """Schritt 250: True, wenn die Sprache der Tags der Programmsprache folgt (Häkchen gesetzt)."""
        v = self.vars.get("TAG_SPRACHE_FOLGT")
        return bool(v is not None and v.get())

    def tag_sprache_sperre_zeigen(self):
        """Schritt 250: Auswahl in der Reiterzeile sperren/freigeben je nach Häkchen „folgt der Programmsprache“."""
        box = getattr(self, "tag_sprache_box", None)
        if box is None:
            return
        if self.tag_sprache_folgt():
            box.configure(state="disabled")
            self.tag_sprache_folgt_info.pack(side="left", padx=(gui_stil.px(8), 0))
        else:
            box.configure(state="readonly")
            self.tag_sprache_folgt_info.pack_forget()

    def _tag_sprache_gesperrt_klick(self, _=None):
        """Schritt 250: Klick auf die gesperrte Auswahl - zur Seite „Technik & System“, wo das Häkchen steht."""
        if self.tag_sprache_folgt():
            self.zeige_seite("system")
            haken = getattr(self, "tag_sprache_folgt_haken", None)
            if haken is not None:
                try:
                    haken.focus_set()
                except tk.TclError:
                    pass
            return "break"
        return None

    def tag_sprache_gewechselt(self, code, name, fragen=True):
        """Schritt 236: neue Tag-Sprache gleich übernehmen und speichern; Hinweis, wo ihre Bibliotheken liegen und dass
        die Tags in den Fotos bleiben, wie sie sind."""
        ft.TAG_SPRACHE = code
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        ordner = ""
        if ft.BIBLIOTHEK_ORDNER:
            try:
                ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
                ft.schreibe_ki_regeln(ft.BIBLIOTHEK_ORDNER)
                ordner = ft.bibliothek_sprach_ordner(ft.BIBLIOTHEK_ORDNER, code)
            except OSError:
                pass
        self.bibliothek_aktualisieren()
        # Schritt 254 (Code-Prüfung): auch die Felder je Tag-Sprache (Schutzliste, Synonyme, Hauptkategorien …) gleich
        # in der neuen Sprache übernehmen - Tag-Editor und Vorschläge lasen sonst bis zum nächsten Lauf die alten
        try:
            gui_einstellungen.uebernehme_einstellungen(self.werte(), pruefe=())
        except Exception:
            pass
        if fragen:
            messagebox.showinfo(gui_einstellungen.TITEL, _se_text("tag_sprache", "gewechselt", sprache=name,
                                                                 ordner=ordner or "-"))

    def baue_technik(self, seite, werte):
        """Schritt 152: Einmal-Einstellungen auf der Seite „Technik & System“ (vorher Reiter „KI-Einstellungen“)."""
        g = self.gruppe(seite, _se_text("gruppen", "server"), 0, "voll")
        g.columnconfigure(1, weight=0)
        # Schritt 176 (Nutzer 28.11.2026: „LM Studio/Ollama/ohne KI“): Auswahl des KI-Servers
        sz = ttk.Frame(g)
        sz.grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, gui_stil.px(4)))
        l = ttk.Label(sz, text=_se_text("beschriftung", "ki_server"))
        l.pack(side="left", padx=(0, gui_stil.px(10)))
        hilfe = next(f[3] for f in gui_einstellungen.FELDER if f[0] == "KI_SERVER")
        gui_dialoge.Hinweis(l, hilfe)
        self.vars["KI_SERVER"] = tk.StringVar(value=werte.get("KI_SERVER") or "lmstudio")
        self.ki_server_knoepfe = {}
        for wert in ("lmstudio", "ollama", "aus"):         # Werte sind Schlüssel (gespeichert), nur Anzeige übersetzt
            rb = ttk.Radiobutton(sz, text=_se_text("ki_server", wert), value=wert, variable=self.vars["KI_SERVER"],
                                 command=lambda w=wert: self.ki_server_gewaehlt(w))
            rb.pack(side="left", padx=(0, gui_stil.px(16)))
            gui_dialoge.Hinweis(rb, hilfe)
            self.ki_server_knoepfe[wert] = rb
        self._merke_feld("KI_SERVER", list(self.ki_server_knoepfe.values()))
        self.feld(g, "LM_STUDIO_URL", 1, werte, breite=32, beschriftung=gui_einstellungen.BESCHRIFTUNG["LM_STUDIO_URL"] + ":")
        self.feld(g, "MAX_BILDSEITE", 1, werte, spalte=1, beschriftung=gui_einstellungen.BESCHRIFTUNG["MAX_BILDSEITE"] + ":")
        for z, (links, rechts) in enumerate((("KI_TEMPERATUR", "MAX_ANTWORT_TOKENS"),
                                             ("KI_TIMEOUT", "KI_MAX_FEHLER_FOLGE")), start=2):
            self.feld(g, links, z, werte, beschriftung=gui_einstellungen.BESCHRIFTUNG[links] + ":")
            self.feld(g, rechts, z, werte, spalte=1, beschriftung=gui_einstellungen.BESCHRIFTUNG[rechts] + ":")
        g = self.gruppe(seite, _se_text("gruppen", "pfade"), 1, "voll")
        self.pfad_zeile(g, 0, "EXIFTOOL_ORDNER", werte, gui_einstellungen.BESCHRIFTUNG["EXIFTOOL_ORDNER"] + ":")
        # Sicherungsordner: dasselbe Feld wie unter „Sicherungen“ (gleiche Variable, beide Stellen gleich)
        l = ttk.Label(g, text=_se_text("beschriftung", "sicherungsordner"))
        l.grid(row=1, column=0, sticky="w", pady=3)
        e = ttk.Entry(g, textvariable=self.vars["SICHERUNG_ORDNER"])
        e.grid(row=1, column=1, sticky="ew", padx=6, pady=3)
        for t in (e, l):
            gui_dialoge.Hinweis(t, _se_text("sicherungsordner_hinweis"))
        k = ttk.Button(g, text=_se_text("durchsuchen"), command=lambda: self._ordner_waehlen(
            "SICHERUNG_ORDNER", _se_text("sicherungsordner_titel")))
        k.grid(row=1, column=2, sticky="ew")
        ttk.Label(g, text=_se_text("beschriftung", "bibliotheken")).grid(row=2, column=0, sticky="w", pady=3)
        b = ttk.Entry(g, takefocus=0)                    # nur Anzeige (fester Ort) - grau, Schritt 172
        b.insert(0, ft.BIBLIOTHEK_ORDNER or "")
        b.state(["readonly"])
        gui_dialoge.Hinweis(b, _se_text("bibliotheken_hinweis"))
        b.grid(row=2, column=1, sticky="ew", padx=6, pady=3)
        self.bibliothek_pfad_feld = b
        k = ttk.Button(g, text=_se_text("oeffnen", "text"), command=self.bibliotheken_oeffnen)
        k.grid(row=2, column=2, sticky="ew")
        gui_dialoge.Hinweis(k, _se_text("oeffnen", "hinweis"))
        # Schritt 165 (Nutzer 28.11.2026: „kann man hier ‚Standard setzen‘ einbauen?“): Vorgabe mit einem Klick zurück
        self.standard_knoepfe = {}
        for zeile, schl, hilfe in ((0, "EXIFTOOL_ORDNER", "exiftool"), (1, "SICHERUNG_ORDNER", "sicherung")):
            wert = gui_einstellungen.STANDARD.get(schl, "")
            k = ttk.Button(g, text=_se_text("standard", "text"), command=lambda s=schl, w=wert: self.vars[s].set(w))
            k.grid(row=zeile, column=3, sticky="ew", padx=(6, 0))
            gui_dialoge.Hinweis(k, _se_text("standard", hilfe, wert=wert))
            self.standard_knoepfe[schl] = k

    def _ordner_waehlen(self, k, titel):
        aktuell = self.vars[k].get()
        start = aktuell if os.path.isdir(aktuell) else os.path.expanduser("~")
        gewaehlt = filedialog.askdirectory(initialdir=start, title=titel)
        if gewaehlt:
            self.vars[k].set(os.path.normpath(gewaehlt))

    # ---------- Bibliotheken (Reiter "Schlagwörter" und "KI-Einstellungen") ----------
    def baue_datei_knoepfe(self, g, zeile, spalte, art, befehl, hilfe, rechts_abstand=False):
        """Schritt 267: unter einem Bibliotheks-Feld rechtsbündig „Datei öffnen“ (die Bibliotheksdatei `art` der
        Tag-Sprache im Texteditor) und „In Bibliothek übernehmen“ (befehl). Merkt die Knöpfe in self.datei_knoepfe[art]
        bzw. self._letzter_uebernehmen."""
        if not hasattr(self, "datei_knoepfe"):
            self.datei_knoepfe = {}
        rahmen = ttk.Frame(g)
        rahmen.grid(row=zeile, column=spalte, sticky="e", pady=(6, 0), padx=(0, gui_stil.px(10)) if rechts_abstand else 0)
        k = ttk.Button(rahmen, text=_se_text("uebernehmen", "text"), command=befehl)
        k.pack(side="right")
        gui_dialoge.Hinweis(k, hilfe)
        d = ttk.Button(rahmen, text=_se_text("datei_oeffnen", "text"), command=lambda: self.bibliothek_datei_oeffnen(art))
        d.pack(side="right", padx=(0, 8))

        def hinweis_text():          # Dateiname beim Darüberfahren neu - die Tag-Sprache wechselt ohne Neustart
            return _se_text("datei_oeffnen", "hinweis", datei=ft.bibliothek_dateiname(art))
        d.bind("<Enter>", lambda _e: setattr(d.hinweis, "text", hinweis_text()), add="+")
        d.hinweis = gui_dialoge.Hinweis(d, hinweis_text())           # nach dem Binden: erst Text neu, dann zeigen
        self.datei_knoepfe[art] = d
        self._letzter_uebernehmen = k
        return d, k

    def baue_bibliotheks_titel(self, g, art):
        """Schritt 267: „Bibliotheken: 6 Dateien ⓘ [Bibliotheken öffnen]“ rechts in der Titelzeile der Karte g (eigenes
        Titel-Element des Rahmens: Titel links, Bibliotheken rechts). Spart die eigene Zeile unter den Feldern - mit den
        Knöpfen „Datei öffnen“/„In Bibliothek übernehmen“ passte die Seite sonst nicht mehr in die Startgröße."""
        kopf = ttk.Frame(g)
        ttk.Label(kopf, text=g.cget("text"), style="Gruppe.TLabelframe.Label").pack(side="left")
        k = ttk.Button(kopf, text=_se_text("bibliotheken_oeffnen", "text"), command=self.bibliotheken_oeffnen)
        k.pack(side="right")
        gui_dialoge.Hinweis(k, _se_text("bibliotheken_oeffnen", "hinweis"))
        info = ttk.Label(kopf, text="", foreground="#1A3358", cursor="question_arrow")
        info.pack(side="right", padx=(6, gui_stil.px(10)))
        info.hinweis = gui_dialoge.Hinweis(info, "")
        ttk.Label(kopf, text=_se_text("beschriftung", "bibliotheken")).pack(side="right")
        kopf.pack_propagate(False)
        g.configure(labelwidget=kopf)
        g.bibliotheks_kopf, kopf.oeffnen_knopf = kopf, k

        def natuerlich():
            """Breite, die Titel + „Bibliotheken: … ⓘ [Bibliotheken öffnen]“ wirklich brauchen."""
            return sum(w.winfo_reqwidth() for w in kopf.winfo_children()) + 6 + gui_stil.px(10) + gui_stil.px(16)

        def breite(_e=None, nur_inhalt=False):
            # das Titel-Element bekommt nur seine angeforderte Größe - Breite der Karte abzüglich der Ränder setzen
            # Schritt 278: nie schmaler als der Inhalt - sonst wurde „Bibliotheken:“ gestaucht. nur_inhalt: für
            # App.mindestbreite, die sonst die AKTUELLE Kartenbreite als Bedarf mitmisst (Fenster maximiert →
            # Mindestbreite = Bildschirmbreite, EXE-Test 07.12.2026)
            rand = 2 * gui_stil.px(14)
            hoehe = max(w.winfo_reqheight() for w in kopf.winfo_children())
            kopf.configure(width=natuerlich() if nur_inhalt else max(natuerlich(), g.winfo_width() - rand),
                           height=hoehe)
        g.bind("<Configure>", breite, add="+")
        breite()
        kopf.anpassen = breite
        self.breite_anpassbar = getattr(self, "breite_anpassbar", []) + [kopf]
        self.bibliothek_infos.append((info, art))
        self.bibliothek_aktualisieren()
        return kopf

    def baue_bibliotheks_zeile(self, seite, zeile, art="vokabular", spalten=3, extra=None):
        """art 'vokabular' = Synonyme, Marken, unerwünschte Tags; 'regeln' = Regeln für die KI.
        Kompakt in EINER Zeile (Nutzer 27.11.2026: „ohne scrollen“): „Bibliotheken: 6 Dateien ⓘ [Bibliotheken öffnen]“,
        die Einzelheiten (Dateinamen, Anzahl Einträge) stehen im Hinweis beim Darüberfahren. extra = weitere Knöpfe
        (Text, Befehl, Hinweis) links neben „Bibliotheken öffnen“."""
        rahmen = ttk.Frame(seite)
        rahmen.grid(row=zeile, column=0, columnspan=spalten, sticky="ew", pady=(6, 0))
        ttk.Label(rahmen, text=_se_text("beschriftung", "bibliotheken")).pack(side="left")
        info = ttk.Label(rahmen, text="", foreground="#1A3358", cursor="question_arrow")
        info.pack(side="left", padx=(6, 0))
        info.hinweis = gui_dialoge.Hinweis(info, "")
        k = ttk.Button(rahmen, text=_se_text("bibliotheken_oeffnen", "text"), command=self.bibliotheken_oeffnen)
        k.pack(side="right")
        gui_dialoge.Hinweis(k, _se_text("bibliotheken_oeffnen", "hinweis"))
        knoepfe = {}
        for text, befehl, hilfe in reversed(extra or ()):
            b = ttk.Button(rahmen, text=text, command=befehl)
            b.pack(side="right", padx=(0, 8))
            gui_dialoge.Hinweis(b, hilfe)
            knoepfe[text] = b
        self.bibliothek_infos.append((info, art))
        self.bibliothek_aktualisieren()
        return knoepfe

    def bibliothek_aktualisieren(self):
        try:
            syn, unerw, info = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
            vokabular = [d for d in info["dateien"] if d not in info["regel_dateien"]]
            def dateien(n):
                return _se_text("bib", "dateien", anzahl=n)
            n_regeln = len(info["regeln"])
            d_vok, d_reg = dateien(len(vokabular)), dateien(len(info["regel_dateien"]))
            # (kurzer Text in der Zeile, Einzelheiten im Hinweis)
            texte = {
                "vokabular": (_se_text("bib", "kurz_vokabular", dateien=d_vok),
                              _se_text("bib", "lang_vokabular", dateien=d_vok, liste=", ".join(vokabular) or "-",
                                       synonyme=ft_zahlen.zahl(len(syn)), unerwuenscht=ft_zahlen.zahl(len(unerw)),
                                       eigene=ft_zahlen.zahl(info.get("eigene", 0)),
                                       bekannt=ft_zahlen.zahl(info.get("bekannt", 0)),
                                       geschuetzt=ft_zahlen.zahl(info.get("geschuetzt", 0)))),
                "regeln": (_se_text("bib", "kurz_regeln", dateien=d_reg,
                                    regeln=_se_text("bib", "regeln_n", anzahl=n_regeln)),
                           _se_text("bib", "lang_regeln", dateien=d_reg, liste=", ".join(info["regel_dateien"]) or "-",
                                    regeln=ft_zahlen.zahl(n_regeln))),
            }
        except OSError as e:
            fehler = _se_text("bib", "fehler", fehler=e)
            nicht = _se_text("bib", "nicht_lesbar")
            texte = {"vokabular": (nicht, fehler), "regeln": (nicht, fehler)}
        for label, art in self.bibliothek_infos:
            kurz, lang = texte[art]
            label.configure(text=kurz)
            if getattr(label, "hinweis", None) is not None:
                label.hinweis.text = lang

    def bibliotheken_oeffnen(self):
        try:
            ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
        except OSError:
            pass
        # Schritt 236: gleich den Ordner der Tag-Sprache öffnen (ordner\de …)
        gui_system.oeffne(ft.bibliothek_sprach_ordner(ft.BIBLIOTHEK_ORDNER) if ft.BIBLIOTHEK_ORDNER else "")
        self.bibliothek_aktualisieren()

    def synonyme_in_bibliothek(self):
        """Schritt 80: eigene Synonyme aus dem (kleinen) Feld in die Bibliothek Eigene_Synonyme.txt übertragen."""
        text = self.vars["TAG_SYNONYME"].get("1.0", "end").strip()
        if not text:
            messagebox.showinfo(gui_einstellungen.TITEL, _se_text("synonyme", "leer"))
            return None
        try:
            eintraege = gui_einstellungen.einlesen("TAG_SYNONYME", "synonyme", text)
        except ValueError as e:
            messagebox.showerror(gui_einstellungen.TITEL, str(e))
            return None
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showwarning(gui_einstellungen.TITEL, _se_text("synonyme", "kein_ordner"))
            return None
        if not messagebox.askyesno(gui_einstellungen.TITEL, _se_text("synonyme", "frage", anzahl=len(eintraege))):
            return None
        try:
            gui_einstellungen.auto_sicherung(self.werte(), self.einstellungs_pfad)
            sicherung = os.path.join(gui_einstellungen.auto_sicherungs_ordner(self.einstellungs_pfad),
                                     time.strftime("Eigene_Synonyme_%Y-%m-%d_%H-%M-%S.txt"))
            neu, ersetzt = ft.uebernimm_eigene_synonyme(ft.BIBLIOTHEK_ORDNER, eintraege, sicherung)
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, _se_text("synonyme", "fehler", fehler=e))
            return None
        self.vars["TAG_SYNONYME"].delete("1.0", "end")
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.bibliothek_aktualisieren()
        messagebox.showinfo(gui_einstellungen.TITEL, _se_text("synonyme", "fertig", anzahl=neu)
                            + (_se_text("synonyme", "ersetzt", anzahl=ersetzt) if ersetzt else "") + ".")
        return neu

    def geschuetzte_in_bibliothek(self):
        """Umbau-Schritt 4: geschützte Tags aus dem (kleinen) Feld in die Bibliothek „Geschuetzte_Tags.txt“ übertragen -
        wie die eigenen Synonyme (Schritt 80). Vorher werden Einstellungen und Bibliothek gesichert."""
        return self._tags_in_bibliothek("GESCHUETZTE_TAGS", "geschuetzt", "geschuetzte",
                                        lambda t: ft.setze_schutz(ft.BIBLIOTHEK_ORDNER, t, True))

    def unerwuenschte_in_bibliothek(self):
        """Schritt 267 (Nutzer 05.12.2026): unerwünschte Tags aus dem Feld in die Bibliothek der unerwünschten Tags
        übertragen - genau wie die geschützten Tags."""
        return self._tags_in_bibliothek("UNERWUENSCHTE_TAGS", "unerwuenscht", "unerwuenschte",
                                        lambda t: ft.trage_unerwuenscht_ein(ft.BIBLIOTHEK_ORDNER, t))

    def regeln_in_bibliothek(self):
        """Schritt 267: eigene Regeln (eine je Zeile) aus dem Feld in die Regel-Bibliothek der Tag-Sprache übertragen -
        wie die anderen Listen. Kommas gehören zur Regel (nicht trennen)."""
        return self._tags_in_bibliothek("PROMPT_REGELN", "ki_regeln", "regeln",
                                        lambda r: ft.trage_ki_regel_ein(ft.BIBLIOTHEK_ORDNER, r), zeilenweise=True)

    def bibliothek_datei_oeffnen(self, art):
        """Schritt 267: die Bibliotheksdatei zu einem Feld (unerwuenscht, eigene, geschuetzt) der Tag-Sprache im
        Texteditor öffnen; fehlt sie, wird sie vorher mit Kopfzeilen angelegt. Gibt den Pfad zurück (Tests)."""
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showwarning(gui_einstellungen.TITEL, _se_text("synonyme", "kein_ordner"))
            return None
        try:
            ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
            if art == "ki_regeln":                     # Schritt 269: Regel-Datei legt nur schreibe_ki_regeln an
                ft.schreibe_ki_regeln(ft.BIBLIOTHEK_ORDNER)
            pfad = ft.bibliothek_datei(ft.BIBLIOTHEK_ORDNER, art)
            gui_system.oeffne(pfad)
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, _se_text("datei_oeffnen", "fehler", fehler=e))
            return None
        return pfad

    def _tags_in_bibliothek(self, feld, art, texte, eintragen, zeilenweise=False):
        """Tags aus einem Mengen-Feld (Komma/Zeilen) in die Bibliothek `art` der Tag-Sprache übertragen: Rückfrage,
        Einstellungen und Bibliothek sichern, `eintragen(tag)` je Tag (True = neu), Feld leeren, speichern."""
        text = self.vars[feld].get("1.0", "end").strip()
        if not text:
            messagebox.showinfo(gui_einstellungen.TITEL, _se_text(texte, "leer"))
            return None
        tags, gesehen, ungeeignet = [], set(), []      # Schreibweise wie eingetippt (das Feld selbst merkt sie klein)
        # Regeln: eine je Zeile; Tag-Listen wie das Feld selbst (gui_einstellungen.einlesen): Komma, Strichpunkt,
        # Zeilenumbruch (Schritt 269 - vorher wurde „Hund; Katze“ ein unwirksamer Eintrag)
        teile = text.splitlines() if zeilenweise else re.split(r"[,;\n]", text)
        for t in (s.strip() for s in teile):
            if t and t.lower() not in gesehen:
                gesehen.add(t.lower())
                (ungeeignet if ft.ungeeigneter_eintrag(t, art) else tags).append(t)
        hinweis = (_se_text("nicht_uebernommen", anzahl=len(ungeeignet), liste=", ".join(ungeeignet))
                   if ungeeignet else "")
        if not tags:                                   # Schritt 269: nur „#…“, „a=b“ … - nichts schreiben
            messagebox.showwarning(gui_einstellungen.TITEL, hinweis.strip())
            return None
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showwarning(gui_einstellungen.TITEL, _se_text("synonyme", "kein_ordner"))
            return None
        if not messagebox.askyesno(gui_einstellungen.TITEL, _se_text(texte, "frage", anzahl=len(tags)) + hinweis):
            return None
        try:
            gui_einstellungen.auto_sicherung(self.werte(), self.einstellungs_pfad)
            ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
            quelle = ft.bibliothek_datei(ft.BIBLIOTHEK_ORDNER, art)                  # Schritt 236: Tag-Sprache
            if os.path.isfile(quelle):
                import shutil
                shutil.copy2(quelle, os.path.join(gui_einstellungen.auto_sicherungs_ordner(self.einstellungs_pfad),
                                                  time.strftime(os.path.splitext(os.path.basename(quelle))[0]
                                                                + "_%Y-%m-%d_%H-%M-%S.txt")))
            neu = sum(1 for t in tags if eintragen(t))
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, _se_text("synonyme", "fehler", fehler=e))
            return None
        self.vars[feld].delete("1.0", "end")
        if ungeeignet:                                 # Schritt 269: nicht Übernommenes bleibt im Feld (wirkt dort weiter)
            self.vars[feld].insert("1.0", ("\n" if zeilenweise else ", ").join(ungeeignet))
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.bibliothek_aktualisieren()
        schon = len(tags) - neu
        messagebox.showinfo(gui_einstellungen.TITEL, _se_text(texte, "fertig", anzahl=neu)
                            + (_se_text(texte, "schon", anzahl=schon) if schon else "") + "." + hinweis)
        return neu


class OrdnerAngabenListe(tk.Frame if tk else object):
    """Schritt 359 (Nutzer-Bild 13.12.2026: „Hier rechts wird es unübersichtlich“ - Textliste „Ordner:  Alben: …“):
    gespeicherte Ordner-Angaben als Blöcke wie „Alben für ganze Ordner“ - Ordnersymbol mit Ampel-Punkt und Name fett,
    darunter je Art eine Zeile (feste Tags und Alben als Chips, Ort als Text), Unterordner eingerückt. Klick wählt den
    Block (blau umrandet). Wie die frühere Listbox: curselection(), see(i), selection_clear(), selection_set(i);
    bei_auswahl(index) nach einem Klick."""

    def __init__(self, eltern, bei_auswahl=None):
        S = gui_stil
        super().__init__(eltern, bg=S.KARTE)
        self.bei_auswahl = bei_auswahl
        self._bloecke, self._wahl = [], None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.cv = tk.Canvas(self, bg="white", highlightthickness=1, highlightbackground=S.RAND, bd=0, width=S.px(200))
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview, style="Duenn.Vertical.TScrollbar")
        self.cv.configure(yscrollcommand=S.rollbalken_bei_bedarf(self.sb))
        self.cv.grid(row=0, column=0, sticky="nsew")
        self.sb.grid(row=0, column=1, sticky="ns")
        self.innen = tk.Frame(self.cv, bg="white")
        self._fenster = self.cv.create_window(0, 0, window=self.innen, anchor="nw")
        self.innen.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfigure(self._fenster, width=e.width))
        # externe Prüfung 15.12.2026: vorher bind_all/unbind_all beim Hinein-/Herausfahren - das löschte die globalen
        # Mausrad-Bindungen aller Rollbereiche (Mausrad im Hauptfenster tot bis zum Neustart). Jetzt einmal zusätzlich
        # (add="+") anmelden; die Rollbereiche überlassen diese Liste ihr selbst (_eigenes_rollen)
        self._eigenes_rollen = True
        wurzel = self._root()                  # Code-Review 390: je Programmfenster (Tk-Wurzel) einmal anmelden
        if not getattr(wurzel, "_oa_rad", False):
            wurzel._oa_rad = True
            self.bind_all("<MouseWheel>", OrdnerAngabenListe._rad_alle, add="+")
        self.leer = tk.Label(self.cv, text="", font=(S.SCHRIFT, 10), fg=S.GRAU, bg="white")

    def _rad(self, e):
        if self.sb.winfo_ismapped():
            self.cv.yview_scroll(gui_stil.rad_schritte(e), "units")
        return "break"          # Code-Review 390: über den Tag-Chips sonst doppelt (eigene + globale Bindung)

    @staticmethod
    def _rad_alle(e):
        """Mausrad über einer Liste „Gespeicherte Angaben“ rollt sie (Anmeldung für alle Fenster, einmal)."""
        try:
            w = e.widget.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError, AttributeError):
            return
        while w is not None and not isinstance(w, OrdnerAngabenListe):
            w = getattr(w, "master", None)
        if w is not None:
            try:
                w._rad(e)
            except tk.TclError:
                pass

    def fuellen(self, eintraege, leer_text=""):
        """eintraege: [{"pfad", "name", "zusatz", "tiefe", "tags", "alben", "ort"}] (Alben schon als Anzeigetext)."""
        S = gui_stil
        for w in self.innen.winfo_children():
            w.destroy()
        self._bloecke, self._wahl = [], None
        for i, e in enumerate(eintraege):
            b = tk.Frame(self.innen, bg="white", highlightthickness=2, highlightbackground="white",
                         highlightcolor="white", padx=S.px(8), pady=S.px(5))
            b.pack(fill="x", padx=(S.px(4) + S.px(18) * e.get("tiefe", 0), S.px(4)), pady=(S.px(3), 0))
            kopf = tk.Frame(b, bg="white")
            kopf.pack(fill="x")
            tk.Label(kopf, image=S.ordner_symbol_stand(e["pfad"]) or "", bg="white").pack(side="left")
            name = tk.Label(kopf, text=e["name"], font=(S.SCHRIFT, 10, "bold"), fg=S.TEXT, bg="white", anchor="w")
            name.pack(side="left")
            if e.get("zusatz"):
                tk.Label(kopf, text=e["zusatz"], font=(S.SCHRIFT, 9), fg=S.GRAU, bg="white").pack(side="left",
                                                                                               padx=(S.px(6), 0))
            gui_dialoge.Hinweis(name, e["pfad"])
            zeilen = tk.Frame(b, bg="white")
            zeilen.pack(fill="x", padx=(S.px(24), 0))
            zeilen.columnconfigure(1, weight=1)
            z = 0
            for art in ("tags", "alben", "entfernt"):
                if e.get(art):
                    titel = _se_text("dialog", "liste_zeile", "entfernt") if art == "entfernt" else \
                        _se_text("dialog", "liste_zeile", "alben") if art == "alben" else \
                        _se_text("dialog", "liste_zeile", "tags")
                    tk.Label(zeilen, text=titel, font=(S.SCHRIFT, 9), fg=S.ROT if art == "entfernt" else S.GRAU,
                             bg="white").grid(row=z, column=0, sticky="nw", pady=(S.px(6), 0), padx=(0, S.px(6)))
                    c = S.TagChips(zeilen, waehlbar=False, min_zeilen=1, max_zeilen=None, grund="white")
                    c.zeige([{"schl": f"{art}{k}", "text": t, "art": "weg" if art == "entfernt" else "voll"}
                             for k, t in enumerate(e[art])])
                    c.grid(row=z, column=1, sticky="ew", pady=(S.px(2), 0))
                    c.cv.bind("<Button-1>", lambda ev, i=i: self._klick(i))
                    c.cv.bind("<MouseWheel>", self._rad)
                    z += 1
            if e.get("ort"):
                tk.Label(zeilen, text=_se_text("dialog", "liste_zeile", "ort"), font=(S.SCHRIFT, 9), fg=S.GRAU,
                         bg="white").grid(row=z, column=0, sticky="nw", pady=(S.px(3), 0), padx=(0, S.px(6)))
                tk.Label(zeilen, text=e["ort"], font=(S.SCHRIFT, 10), fg=S.AKZENT_DUNKEL, bg="white", anchor="w",
                         justify="left", wraplength=S.px(300)).grid(row=z, column=1, sticky="w", pady=(S.px(3), 0))
            for w in [b, kopf, zeilen] + list(kopf.winfo_children()) + [x for x in zeilen.winfo_children()
                                                                       if isinstance(x, tk.Label)]:
                w.bind("<Button-1>", lambda ev, i=i: self._klick(i))
                w.configure(cursor="hand2")
            self._bloecke.append(b)
        if eintraege:
            self.leer.place_forget()
        else:
            self.leer.configure(text=leer_text)
            self.leer.place(relx=0.5, rely=0.15, anchor="n")
        self.cv.yview_moveto(0)

    def _klick(self, i):
        self.selection_set(i)
        if self.bei_auswahl:
            self.bei_auswahl(i)

    def curselection(self):
        return () if self._wahl is None else (self._wahl,)

    def selection_clear(self, *_):
        self.selection_set(None)

    def selection_set(self, i):
        S = gui_stil
        self._wahl = i if i is not None and 0 <= i < len(self._bloecke) else None
        for k, b in enumerate(self._bloecke):
            farbe = S.AKZENT if k == self._wahl else "white"
            try:
                b.configure(highlightbackground=farbe, highlightcolor=farbe)
            except tk.TclError:
                pass

    def see(self, i):
        try:
            self.update_idletasks()
            b = self._bloecke[i]
            hoehe = max(1, self.innen.winfo_height())
            oben, sicht = b.winfo_y(), self.cv.winfo_height()
            erst, letzt = self.cv.yview()
            if oben < erst * hoehe or oben + b.winfo_height() > letzt * hoehe:
                self.cv.yview_moveto(max(0.0, (oben - sicht / 3) / hoehe))
        except (IndexError, tk.TclError):
            pass
