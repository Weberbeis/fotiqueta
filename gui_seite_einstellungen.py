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
        # Nicht gespeichert und nach jedem Lauf wieder aus - sonst fährt der Rechner Tage später unerwartet herunter
        self.herunterfahren = tk.BooleanVar(value=False)
        h = ttk.Checkbutton(g, text=_se_text("herunterfahren", "text"), variable=self.herunterfahren)
        h.grid(row=7, column=0, columnspan=3, sticky="w", pady=(2, 0))
        gui_dialoge.Hinweis(h, _se_text("herunterfahren", "hinweis",
                                        minuten=gui_system.HERUNTERFAHREN_SEKUNDEN // 60))
        # Schritt 155 (Prototyp): Häkchen für die Gesichter NUR auf der Seite „Gesichter“ - hier eine Statuszeile je Modus,
        # mit Sprung zur Einstellung (Nutzer 27.11.2026); Text setzt gesichter_zeile_zeigen
        gz = tk.Frame(g, bg=gui_stil.KARTE)
        gz.grid(row=8, column=0, columnspan=3, sticky="w", pady=(gui_stil.px(8), 0))
        tk.Label(gz, text="☺", font=(gui_stil.SCHRIFT, 11), fg=gui_stil.GRAU, bg=gui_stil.KARTE).pack(side="left",
                                                                                                     padx=(2, 6))
        self.gesichter_zeile = tk.Label(gz, text="", font=(gui_stil.SCHRIFT, 9), fg=gui_stil.TEXT, bg=gui_stil.KARTE)
        self.gesichter_zeile.pack(side="left")
        l = tk.Label(gz, text=_se_text("aendern"), font=(gui_stil.SCHRIFT, 9, "underline"), fg=gui_stil.AKZENT,
                     bg=gui_stil.KARTE, cursor="hand2")
        l.pack(side="left", padx=8)
        l.bind("<Button-1>", lambda e: self.zeige_seite("gesichter"))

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
        if "BILD_ORDNER" in self.vars:
            self.vars["BILD_ORDNER"].trace_add("write", lambda *a: self.ordner_angaben_info_zeigen())
        self.ordner_angaben_info_zeigen()

        g = self.gruppe(seite, _se_text("gruppen", "ortsdaten"), 1, 1)
        # kurze Beschriftungen (die Erklärung steht im Hinweis), damit die halbe Breite reicht
        self.feld(g, "GPS_ZU_ORT_AUFLOESEN", 0, werte, beschriftung=_se_text("beschriftung", "gps"))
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

    def ordner_angaben_info_zeigen(self):
        """Schritt 114: kurze Anzeige neben dem Knopf - wie viele Ordner-Angaben für den Bilderordner gelten."""
        try:
            ordner = self.vars["BILD_ORDNER"].get().strip() if "BILD_ORDNER" in self.vars else ""
            n = len(ft_ordnerangaben.ordner_angaben_liste(ordner)) if ordner and os.path.isdir(ordner) else 0
            self.ordner_angaben_info.configure(text=_se_text("ordner_angaben_info", anzahl=n) if n else "")
        except (tk.TclError, AttributeError, OSError):
            pass

    def ordner_angaben_oeffnen(self):
        """Schritt 114: Dialog „Ordner-Angaben“ - feste Tags und Ort je Ordner (gilt für Unterordner mit)."""
        basis = self.vars["BILD_ORDNER"].get().strip()
        if not basis or not os.path.isdir(basis):
            messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "bilderordner_fehlt"))
            return
        d = tk.Toplevel(self.root)
        d.title(_se_text("dialog", "titel"))
        d.transient(self.root)
        self.ordner_angaben_dialog = d                          # für Tests
        f = max(1.0, d.winfo_fpixels("1i") / 96)                # Schritt 116: gleich breit genug (mit Skalierung)
        d.geometry(f"{int(960 * f)}x{int(560 * f)}")
        d.minsize(int(760 * f), int(480 * f))
        r = ttk.Frame(d, padding=12)
        r.pack(fill="both", expand=True)
        r.columnconfigure(1, weight=1)
        ttk.Label(r, text=_se_text("dialog", "erklaerung"), foreground=gui_stil.GRAU, justify="left",
                  wraplength=int(900 * f)).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        werte = {"ordner": tk.StringVar(value=basis), "tags": tk.StringVar(), "ort": tk.StringVar(),
                 "bundesland": tk.StringVar(), "land": tk.StringVar()}
        self.ordner_angaben_werte = werte                       # für Tests

        def laden(*_):
            a = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get())
            werte["tags"].set(", ".join(a["tags"]))
            for k in ("ort", "bundesland", "land"):
                werte[k].set(a[k])

        def geaendert():
            """Schritt 116: Weichen die Felder von der gespeicherten Datei ab?"""
            a = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get())
            tags = [t.strip().lower() for t in werte["tags"].get().split(",") if t.strip()]
            return (tags != [t.lower() for t in a["tags"]]
                    or any(" ".join(werte[k].get().split()) != a[k] for k in ("ort", "bundesland", "land")))

        def weiter_trotz_aenderung():
            """Ungespeicherte Eingaben: fragen, ob gespeichert werden soll. False = abbrechen (nichts tun)."""
            if not geaendert():
                return True
            antwort = messagebox.askyesnocancel(
                gui_einstellungen.TITEL, _se_text("dialog", "nicht_gespeichert",
                                                  ordner=os.path.basename(werte['ordner'].get()) or werte['ordner'].get()),
                parent=d)
            if antwort is None:
                return False
            if antwort:
                speichern()
            return True

        def waehlen():
            if not weiter_trotz_aenderung():
                return
            neu = filedialog.askdirectory(parent=d, initialdir=werte["ordner"].get(), title=_se_text("dialog", "ordner_waehlen"))
            if neu:
                werte["ordner"].set(os.path.normpath(neu))
                laden()
                markieren()
        ttk.Label(r, text=_se_text("dialog", "ordner")).grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(r, textvariable=werte["ordner"], state="readonly").grid(row=1, column=1, sticky="ew", padx=6)
        ttk.Button(r, text=_se_text("dialog", "durchsuchen"), command=waehlen).grid(row=1, column=2, sticky="e")
        for z, k in enumerate(("tags", "ort", "bundesland", "land"), 2):
            ttk.Label(r, text=_se_text("dialog", "felder", k)).grid(row=z, column=0, sticky="w", pady=3)
            ttk.Entry(r, textvariable=werte[k]).grid(row=z, column=1, columnspan=2, sticky="ew", padx=6)
        ttk.Label(r, text=_se_text("dialog", "vorhandene")).grid(
            row=6, column=0, columnspan=3, sticky="w", pady=(10, 2))
        # exportselection=False: die Markierung bleibt, auch wenn man danach in ein Eingabefeld klickt (Schritt 116)
        liste = tk.Listbox(r, height=6, activestyle="none", exportselection=False)
        liste.grid(row=7, column=0, columnspan=3, sticky="nsew")
        r.rowconfigure(7, weight=1)
        eintraege = []

        def liste_fuellen():
            liste.delete(0, "end")
            eintraege.clear()
            for o, a in ft_ordnerangaben.ordner_angaben_liste(basis):
                name = os.path.relpath(o, basis) if os.path.normcase(o).startswith(os.path.normcase(basis)) else o
                teile = ([", ".join(a["tags"])] if a["tags"] else []) + \
                    ([ft_ordnerangaben.ordner_angaben_ort_text(a)] if ft_ordnerangaben.ordner_angaben_ort(a) else [])
                liste.insert("end", f"{_se_text('dialog', 'bilderordner') if name == '.' else name}:  " + "  |  ".join(teile))
                eintraege.append(o)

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
            knopf_schalten()
        liste.bind("<<ListboxSelect>>", gewaehlt)

        def speichern():
            try:
                ft_ordnerangaben.ordner_angaben_speichern(werte["ordner"].get(), werte["tags"].get(),
                                                         werte["ort"].get(), werte["bundesland"].get(),
                                                         werte["land"].get())
            except OSError as e:
                messagebox.showerror(gui_einstellungen.TITEL, _se_text("dialog", "speichern_fehler", fehler=e), parent=d)
                return
            liste_fuellen()
            markieren()
            self.ordner_angaben_info_zeigen()

        def entfernen():
            sel = liste.curselection()
            if not sel:
                return
            o = eintraege[sel[0]]
            if not messagebox.askyesno(gui_einstellungen.TITEL,
                                       _se_text("dialog", "entfernen_frage", ordner=os.path.basename(o) or o), parent=d):
                return
            werte["ordner"].set(o)
            for k in ("tags", "ort", "bundesland", "land"):
                werte[k].set("")
            speichern()

        def schliessen(_=None):
            if weiter_trotz_aenderung():
                d.destroy()
        kn = ttk.Frame(r)
        kn.grid(row=8, column=0, columnspan=3, sticky="e", pady=(10, 0))
        ttk.Button(kn, text=_se_text("dialog", "speichern"), command=speichern).pack(side="left", padx=4)
        b_entfernen = ttk.Button(kn, text=_se_text("dialog", "entfernen"), command=entfernen, state="disabled")
        b_entfernen.pack(side="left", padx=4)
        gui_dialoge.Hinweis(b_entfernen, _se_text("dialog", "entfernen_hinweis"))
        ttk.Button(kn, text=_se_text("dialog", "schliessen"), command=schliessen).pack(side="left", padx=4)
        self.ordner_angaben_knoepfe = {"entfernen": b_entfernen, "speichern": speichern, "liste": liste,
                                       "geaendert": geaendert}           # für Tests
        laden()
        liste_fuellen()
        markieren()
        d.bind("<Escape>", schliessen)
        d.protocol("WM_DELETE_WINDOW", schliessen)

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
            messagebox.showinfo(gui_einstellungen.TITEL, _se_text("tag_sprache", "waehrend_lauf"))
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
