"""Fotiqueta: Reiter Fotos taggen, Metadaten schreiben, Schlagwörter, KI-Einstellungen.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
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


class SeiteEinstellungen:
    """Reiter Fotos taggen, Metadaten schreiben, Schlagwörter, KI-Einstellungen - Teil des Hauptfensters (App erbt davon)."""

    def baue_reiter_fotos_taggen(self, seite, werte):
        # Modus: seit Schritt 151 der Umschalter oben auf der Seite „Fotos taggen“ (setze_modus); gespeichert werden
        # weiter die zwei Schalter NUR_VERGLEICHEN / NUR_ANALYSIEREN. Hier bleibt der Rahmen „Ablauf“.
        g = self.gruppe(seite, "Ablauf", 0, 0)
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
        self.kurzfeld(zz, "VERGLEICH_NAME", werte, "Vergleichsmodus: Bezeichnung (optional)", breite=28)
        self.vergleich_name_zeile = zz       # Schritt 151: außerhalb des Vergleichsmodus ausgegraut (_modus_zeigen)
        pz = ttk.Frame(g)
        pz.grid(row=6, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.kurzfeld(pz, "PROBELAUF_AKTIV", werte, "Probelauf: nach")
        w = self.kurzfeld(pz, "PROBELAUF_ANZAHL", werte, breite=5)
        w.pack_configure(padx=4)
        rest = ttk.Label(pz, text="verarbeiteten Bildern stoppen")
        rest.pack(side="left")
        gui_dialoge.Hinweis(rest, hilfe["PROBELAUF_ANZAHL"])
        self._merke_feld("PROBELAUF_ANZAHL", [rest])     # wird mit dem Probelauf ausgegraut (Nutzer 27.11.2026)
        # Nicht gespeichert und nach jedem Lauf wieder aus - sonst fährt der Rechner Tage später unerwartet herunter
        self.herunterfahren = tk.BooleanVar(value=False)
        h = ttk.Checkbutton(g, text="Am Ende den Rechner herunterfahren", variable=self.herunterfahren)
        h.grid(row=7, column=0, columnspan=3, sticky="w", pady=(2, 0))
        gui_dialoge.Hinweis(h, f"Nur für den nächsten Lauf (wird nicht gespeichert). Heruntergefahren wird nur nach einem normal "
                   f"beendeten Lauf - nicht, wenn Sie selbst 'Stoppen' drücken - mit {gui_system.HERUNTERFAHREN_SEKUNDEN // 60} "
                   f"Minuten Vorwarnung und Knopf 'Herunterfahren abbrechen'. Ergebnis und CSV-Bericht sind gespeichert.")
        # Schritt 155 (Prototyp): Häkchen für die Gesichter NUR auf der Seite „Gesichter“ - hier eine Statuszeile je Modus,
        # mit Sprung zur Einstellung (Nutzer 27.11.2026); Text setzt gesichter_zeile_zeigen
        gz = tk.Frame(g, bg=gui_stil.KARTE)
        gz.grid(row=8, column=0, columnspan=3, sticky="w", pady=(gui_stil.px(8), 0))
        tk.Label(gz, text="☺", font=(gui_stil.SCHRIFT, 11), fg=gui_stil.GRAU, bg=gui_stil.KARTE).pack(side="left",
                                                                                                     padx=(2, 6))
        self.gesichter_zeile = tk.Label(gz, text="", font=(gui_stil.SCHRIFT, 9), fg=gui_stil.TEXT, bg=gui_stil.KARTE)
        self.gesichter_zeile.pack(side="left")
        l = tk.Label(gz, text="ändern …", font=(gui_stil.SCHRIFT, 9, "underline"), fg=gui_stil.AKZENT,
                     bg=gui_stil.KARTE, cursor="hand2")
        l.pack(side="left", padx=8)
        l.bind("<Button-1>", lambda e: self.zeige_seite("gesichter"))

        g = self.gruppe(seite, "Welche Bilder überspringen?", 0, 1)
        for z, k in enumerate(("GLEICHES_MODELL_UEBERSPRINGEN", "BEREITS_GETAGGTE_UEBERSPRINGEN",
                               "EXIFTOOL_MARKER_UEBERSPRINGEN", "PROBLEMBILDER_UEBERSPRINGEN", "UNSCHAERFE_HINWEIS")):
            # Schritt 197 (Nutzer 29.11.2026): „…Personen allein zählen nicht)“ wurde rechts abgeschnitten - steht im Hinweis
            beschriftung = {"BEREITS_GETAGGTE_UEBERSPRINGEN": "Alle bereits getaggten Bilder überspringen (inkl. digiKam)",
                            "EXIFTOOL_MARKER_UEBERSPRINGEN": "Alle von Fotiqueta bearbeiteten Bilder überspringen"}.get(k)
            self.feld(g, k, z, werte, beschriftung=beschriftung)
        uz = ttk.Frame(g)
        uz.grid(row=5, column=0, columnspan=3, sticky="w", padx=(22, 0))
        self.kurzfeld(uz, "UNSCHAERFE_GRENZE", werte, "Grenze für „möglicherweise unscharf“:", breite=6)

        # Schritt 121: eigener Rahmen (vorher im Rahmen „Ortsdaten“ – dort sah es nach „nur Ort“ aus); der Titel sagt,
        # dass die Angaben auch für Unterordner gelten (Nutzerwunsch 24.11.2026)
        # Schritt 151, Nachtrag 2 (Nutzer 27.11.2026): „Ordner-Angaben“ klang nach Ordnerwahl - jetzt „Feste Tags & Ort“
        # Nutzer 27.11.2026: „Das geht ganz leicht nebeneinander“ - links Feste Tags & Ort, rechts Ortsdaten
        g = self.gruppe(seite, "Feste Tags & Ort je Ordner (gilt auch für Unterordner)", 1, 0)
        oz = ttk.Frame(g)
        oz.grid(row=0, column=0, columnspan=3, sticky="w")
        k = ttk.Button(oz, text="Feste Tags & Ort …", command=self.ordner_angaben_oeffnen)
        k.pack(side="left")
        gui_dialoge.Hinweis(k, gui_texte.FESTE_TAGS_HINWEIS)
        # Schritt 129: der Dialog bleibt (schnell für einen Ordner), daneben der Weg in den Tag-Editor
        k = ttk.Button(oz, text="Tag-Editor …", command=self.tageditor_oeffnen)
        k.pack(side="left", padx=(6, 0))
        gui_dialoge.Hinweis(k, "Öffnet den Tag-Editor für den Bilderordner: feste Tags & Ort je Ordner bearbeiten und gleich in "
                   "die vorhandenen Fotos schreiben, Tags und Ort einzelner oder vieler Fotos korrigieren.")
        self.ordner_angaben_info = ttk.Label(oz, text="", foreground="#555")
        self.ordner_angaben_info.pack(side="left", padx=(10, 0))
        if "BILD_ORDNER" in self.vars:
            self.vars["BILD_ORDNER"].trace_add("write", lambda *a: self.ordner_angaben_info_zeigen())
        self.ordner_angaben_info_zeigen()

        g = self.gruppe(seite, "Ortsdaten (GPS & OpenStreetMap)", 1, 1)
        # kurze Beschriftungen (die Erklärung steht im Hinweis), damit die halbe Breite reicht
        self.feld(g, "GPS_ZU_ORT_AUFLOESEN", 0, werte, beschriftung="GPS-Koordinaten in Ortsnamen umwandeln")
        ttk.Label(g, text="Vorsilben entfernen:").grid(row=1, column=0, sticky="w", pady=2)
        # Ein Eintrag über die volle Breite (Wunsch des Nutzers) - der Wert bleibt eine mit Komma getrennte Liste
        self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"] = tk.StringVar(value=werte["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e = ttk.Entry(g, textvariable=self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(6, 0), pady=2)
        gui_dialoge.Hinweis(e, hilfe["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        self.feld(g, "GEO_MAX_FEHLER", 2, werte, beschriftung="Abschalten nach Fehlern in Folge:")

    def ordner_angaben_info_zeigen(self):
        """Schritt 114: kurze Anzeige neben dem Knopf - wie viele Ordner-Angaben für den Bilderordner gelten."""
        try:
            ordner = self.vars["BILD_ORDNER"].get().strip() if "BILD_ORDNER" in self.vars else ""
            n = len(ft_ordnerangaben.ordner_angaben_liste(ordner)) if ordner and os.path.isdir(ordner) else 0
            self.ordner_angaben_info.configure(text=f"{ft_zahlen.zahl(n)} Ordner mit festen Tags/Ort" if n else "")
        except (tk.TclError, AttributeError, OSError):
            pass

    def ordner_angaben_oeffnen(self):
        """Schritt 114: Dialog „Ordner-Angaben“ - feste Tags und Ort je Ordner (gilt für Unterordner mit)."""
        basis = self.vars["BILD_ORDNER"].get().strip()
        if not basis or not os.path.isdir(basis):
            messagebox.showerror(gui_einstellungen.TITEL, "Bitte zuerst oben einen Bilderordner wählen.")
            return
        d = tk.Toplevel(self.root)
        d.title("Feste Tags & Ort je Ordner")
        d.transient(self.root)
        self.ordner_angaben_dialog = d                          # für Tests
        f = max(1.0, d.winfo_fpixels("1i") / 96)                # Schritt 116: gleich breit genug (mit Skalierung)
        d.geometry(f"{int(960 * f)}x{int(560 * f)}")
        d.minsize(int(760 * f), int(480 * f))
        r = ttk.Frame(d, padding=12)
        r.pack(fill="both", expand=True)
        r.columnconfigure(1, weight=1)
        ttk.Label(r, text="Gilt für den gewählten Ordner und alle Unterordner – auch bei späteren Läufen. Ein "
                          "Unterordner kann eigene Angaben haben, die dann vorgehen. Feste Tags kommen in jedes "
                          "Foto (als Ihre eigenen Tags). Der Ort gilt nur für Fotos OHNE GPS. Beides bekommt auch die "
                          "KI als Hinweis.\nWirksam ist nur, was unten in der Liste steht – Eingaben erst mit "
                          "„Speichern“ übernehmen.", foreground="#444", justify="left",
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
                gui_einstellungen.TITEL, f"Die Eingaben für „{os.path.basename(werte['ordner'].get()) or werte['ordner'].get()}“ sind "
                       "noch nicht gespeichert.\n\nJetzt speichern?", parent=d)
            if antwort is None:
                return False
            if antwort:
                speichern()
            return True

        def waehlen():
            if not weiter_trotz_aenderung():
                return
            neu = filedialog.askdirectory(parent=d, initialdir=werte["ordner"].get(), title="Ordner wählen")
            if neu:
                werte["ordner"].set(os.path.normpath(neu))
                laden()
                markieren()
        ttk.Label(r, text="Ordner:").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(r, textvariable=werte["ordner"], state="readonly").grid(row=1, column=1, sticky="ew", padx=6)
        ttk.Button(r, text="Durchsuchen …", command=waehlen).grid(row=1, column=2, sticky="e")
        for z, (k, text) in enumerate((("tags", "Feste Tags (mit Komma):"), ("ort", "Ort:"),
                                       ("bundesland", "Bundesland:"), ("land", "Land:")), 2):
            ttk.Label(r, text=text).grid(row=z, column=0, sticky="w", pady=3)
            ttk.Entry(r, textvariable=werte[k]).grid(row=z, column=1, columnspan=2, sticky="ew", padx=6)
        ttk.Label(r, text="Vorhandene Angaben im Bilderordner (anklicken zum Bearbeiten):").grid(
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
                liste.insert("end", f"{'(Bilderordner)' if name == '.' else name}:  " + "  |  ".join(teile))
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
                messagebox.showerror(gui_einstellungen.TITEL, f"Konnte nicht speichern: {e}", parent=d)
                return
            liste_fuellen()
            markieren()
            self.ordner_angaben_info_zeigen()

        def entfernen():
            sel = liste.curselection()
            if not sel:
                return
            o = eintraege[sel[0]]
            if not messagebox.askyesno(gui_einstellungen.TITEL, f"Die Angaben für „{os.path.basename(o) or o}“ entfernen?\n\n"
                                              "Bereits getaggte Fotos behalten die festen Tags zunächst. Beim nächsten "
                                              "Lauf über diese Fotos werden sie wieder entfernt (Ihre eigenen Tags "
                                              "bleiben).", parent=d):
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
        ttk.Button(kn, text="Speichern", command=speichern).pack(side="left", padx=4)
        b_entfernen = ttk.Button(kn, text="Markierte Angaben entfernen", command=entfernen, state="disabled")
        b_entfernen.pack(side="left", padx=4)
        gui_dialoge.Hinweis(b_entfernen, "Erst unten in der Liste einen Eintrag markieren.")
        ttk.Button(kn, text="Schließen", command=schliessen).pack(side="left", padx=4)
        self.ordner_angaben_knoepfe = {"entfernen": b_entfernen, "speichern": speichern, "liste": liste,
                                       "geaendert": geaendert}           # für Tests
        laden()
        liste_fuellen()
        markieren()
        d.bind("<Escape>", schliessen)
        d.protocol("WM_DELETE_WINDOW", schliessen)

    def baue_reiter_metadaten(self, seite, werte):
        """Unterreiter „Metadaten“ (Schritt 152, Gliederung wie im Prototyp)."""
        g = self.gruppe(seite, "Vorhandene Metadaten", 0, 0)
        for z, k in enumerate(("KI_TAGS_ERSETZEN", "KI_BESCHREIBUNG_ERSETZEN", "ALTE_CSV_AUSWERTEN",
                               "MARKER_OHNE_PROTOKOLL_ALS_KI")):
            self.feld(g, k, z, werte)
        g = self.gruppe(seite, "Datei, Norm & Bericht", 0, 1)
        for z, k in enumerate(("UNVERAENDERTE_NICHT_SCHREIBEN", "DATEIDATUM_ERHALTEN", "IPTC_NORMGERECHT")):
            self.feld(g, k, z, werte, beschriftung="IPTC-Werte normgerecht kürzen (XMP behält den vollen Text)"
                      if k == "IPTC_NORMGERECHT" else None)
        # CSV-Bericht hier statt in einer eigenen Karte (Platz für „digiKam“, Nutzer 27.11.2026: „ohne scrollen“);
        # die Dateinamen stehen im Hinweis
        self.feld(g, "CSV_EXPORTIEREN", 3, werte)
        g.rowconfigure(4, weight=1)
        # eigener, rot hervorgehobener Rahmen: ersetzt auch eigene Tags (Schritt 124)
        g = self.gruppe(seite, "Alle vorhandenen Tags ersetzen", 1, "voll")
        self.feld(g, "ALLE_TAGS_ERSETZEN", 0, werte)
        # Umbau-Schritt 4: Text je nach Sicherungsordner (_alle_tags_hinweis_zeigen); Klick führt zu „Sicherungen“
        self.alle_tags_hinweis = ttk.Label(g, text="", foreground=gui_stil.GRAU)
        self.alle_tags_hinweis.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 0))
        self.alle_tags_hinweis.bind("<Button-1>", lambda e: None if self._sicherungsordner_gesetzt()
                                    else self.zeige_seite("sicherungen"))
        # digiKam (vorher unter „Schlagwörter“): bestimmt, wie die Tags geschrieben werden - in EINER Zeile
        g = self.gruppe(seite, "Tag-Hierarchie", 2, "voll")   # Doku-Runde 201: allgemeiner (vorher „digiKam“)
        dz = ttk.Frame(g)
        dz.grid(row=0, column=0, columnspan=3, sticky="w")
        self.kurzfeld(dz, "DIGIKAM_TAGSLIST_ERGAENZEN", werte)
        ttk.Label(dz, text="").pack(side="left", padx=gui_stil.px(8))
        self.kurzfeld(dz, "DIGIKAM_KI_ELTERNTAG", werte, "Eltern-Tag:", breite=14)
        self.kurzfeld(dz, "DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN", werte)

    def baue_reiter_schlagwoerter(self, seite, werte):
        """Unterreiter „Schlagwörter“: nur die Nachbearbeitung der KI-Tags (Schritt 152; was die KI erfährt, steht
        jetzt unter „KI & Kontext“)."""
        g = self.gruppe(seite, "Tag-Anzahl & Angleichen", 0, 0)
        az = ttk.Frame(g)
        az.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.kurzfeld(az, "KI_MIN_TAGS", werte, "Mindestens:", breite=4)
        self.kurzfeld(az, "TAG_ANZAHL", werte, "Gewünscht:", breite=6)
        self.kurzfeld(az, "KI_MAX_TAGS", werte, "Höchstens:", breite=4)
        self.feld(g, "BESTAND_ANGLEICHEN", 1, werte)
        self.feld(g, "OBERBEGRIFFE_WEGLASSEN", 2, werte)
        self.feld(g, "ANLASS_AUS_ORDNER", 3, werte)
        g = self.gruppe(seite, "Prüfung", 0, 1)
        for z, k in enumerate(("RECHTSCHREIBPRUEFUNG", "UNBEKANNTE_TAGS_WEGLASSEN", "VERWANDTSCHAFT_ERLAUBEN",
                               "UNERWUENSCHTE_AUS_VORHANDENEN", "SYNONYME_AUF_VORHANDENE")):
            self.feld(g, k, z, werte)

        # Die drei eigenen Listen NEBENEINANDER (Nutzer 27.11.2026: „ohne scrollen“, „nebeneinander!“), Beschriftung
        # jeweils darüber; die Schutzliste (Schritt 140) gehört als eigene Liste mit in diese Karte
        g = self.gruppe(seite, "Eigene Listen & Bibliotheken", 1, "voll")
        g.columnconfigure(1, weight=0)
        for sp in range(3):
            g.columnconfigure(sp, weight=1, uniform="listen")
        self.feld_oben(g, "UNERWUENSCHTE_TAGS", 0, werte, spalte=0, beschriftung="Unerwünschte Tags (mit Komma getrennt)")
        self.feld_oben(g, "TAG_SYNONYME", 0, werte, spalte=1, beschriftung="Eigene Synonyme (eine Zeile je Eintrag: alt = neu)")
        self.vars["SCHUTZLISTE_AKTIV"] = tk.BooleanVar(value=werte["SCHUTZLISTE_AKTIV"])
        schutz = ttk.Checkbutton(g, text="Geschützte Tags (Schutzliste aktiv)", variable=self.vars["SCHUTZLISTE_AKTIV"])
        gui_dialoge.Hinweis(schutz, next(f[3] for f in gui_einstellungen.FELDER if f[0] == "SCHUTZLISTE_AKTIV"))
        self._merke_feld("SCHUTZLISTE_AKTIV", [schutz])
        self.feld_oben(g, "GESCHUETZTE_TAGS", 0, werte, spalte=2, kopf=schutz)
        for sp in (0, 1):                                    # Abstand zwischen den drei Feldern
            for w in g.grid_slaves(column=sp):
                w.grid_configure(padx=(0, gui_stil.px(10)))
        self.baue_bibliotheks_zeile(g, 2, "vokabular", spalten=1)
        g.grid_slaves(row=2, column=0)[0].grid_configure(padx=(0, gui_stil.px(10)))
        # „In Bibliothek übernehmen“ je Feld direkt darunter (Umbau-Schritt 4: auch für die geschützten Tags) - in
        # derselben Zeile wie „Bibliotheken: …“, damit die Karte nicht höher wird
        for sp, befehl, hilfe in (
                (1, self.synonyme_in_bibliothek,                                           # Schritt 80
                 "Schreibt die eigenen Synonyme aus dem Feld darüber in die Bibliothek „Eigene_Synonyme.txt“ und leert "
                 "das Feld. Sie gelten dort genauso: genau so geschrieben und mit Vorrang. Bearbeiten über "
                 "„Bibliotheken öffnen“."),
                (2, self.geschuetzte_in_bibliothek,
                 "Schreibt die geschützten Tags aus dem Feld darüber in die Bibliothek „Geschuetzte_Tags.txt“ und leert "
                 "das Feld. Sie gelten dort genauso. Bearbeiten über „Bibliotheken öffnen“ oder im Tag-Editor per "
                 "Rechtsklick „Tag schützen“.")):
            k = ttk.Button(g, text="In Bibliothek übernehmen", command=befehl)
            # rechtsbündig unter dem Feld wie „Bibliotheken öffnen“ links (Nutzer 28.11.2026: „das sollte gleich sein“)
            k.grid(row=2, column=sp, sticky="e", pady=(6, 0), padx=(0, gui_stil.px(10)) if sp < 2 else 0)
            gui_dialoge.Hinweis(k, hilfe)
            if sp == 1:
                self.synonyme_knopf = k
            else:
                self.geschuetzte_knopf = k
        # digiKam steht seit 27.11.2026 im Unterreiter „Metadaten“ (bestimmt, wie geschrieben wird)

    def baue_reiter_ki(self, seite, werte):
        """Unterreiter „KI & Kontext“: alles, was die KI erfährt, an EINER Stelle (Schritt 152; vorher auf drei
        Reiter verteilt) + KI-Regeln + Hauptkategorien. Technische Werte stehen unter „Technik & System“."""
        g = self.gruppe(seite, "Was die KI erfährt", 0, "voll")
        ttk.Label(g, text="Alles, was zusätzlich zum Bild an die KI geht. Mehr Hinweise = passendere Tags, aber auch "
                          "mehr Wiederholung vorhandener Tags.", foreground=gui_stil.GRAU).grid(
            row=0, column=0, columnspan=6, sticky="w", pady=(0, 4))
        self.feld(g, "AUFNAHMEZEIT_AN_KI", 1, werte)
        self.feld(g, "TAGESZEIT_PRUEFEN", 1, werte, spalte=1)
        self.feld(g, "VORHANDENE_TAGS_ALS_KONTEXT", 2, werte)
        self.feld(g, "ORDNERNAME_AN_KI", 2, werte, spalte=1,
                  beschriftung="Ordnernamen als Hinweis auf Anlass und Ort an die KI geben")
        vz = ttk.Frame(g)
        vz.grid(row=3, column=0, columnspan=6, sticky="w")
        self.kurzfeld(vz, "VORHANDENE_TAGS_ALS_VORLAGE", werte)
        ttk.Label(vz, text="     ").pack(side="left")
        self.kurzfeld(vz, "MAX_VORLAGE_TAGS", werte, "Höchstzahl Vorlage-Tags:", breite=5)
        # Hinweis mit dem Link IM Satz und nur so breit wie der Text (Nutzer 27.11.2026: Link ganz rechts war weit weg
        # vom Text, auf den er sich bezieht)
        # rechts neben „Vorlage-Tags“ (dort war die Zeile frei - spart eine Zeile, „ohne scrollen“)
        hinweis = tk.Frame(g, bg=gui_stil.AKZENT_HELL, padx=gui_stil.px(8), pady=gui_stil.px(3))
        hinweis.grid(row=3, column=3, columnspan=3, sticky="w", pady=2)
        schrift = (gui_stil.SCHRIFT, 9)
        tk.Label(hinweis, text="ℹ  Auch ", font=schrift, fg=gui_stil.AKZENT_DUNKEL, bg=gui_stil.AKZENT_HELL,
                 padx=0, pady=0).pack(side="left")
        l = tk.Label(hinweis, text="Feste Tags & Ort je Ordner", font=schrift + ("underline",), fg=gui_stil.AKZENT,
                     bg=gui_stil.AKZENT_HELL, cursor="hand2", padx=0, pady=0)
        l.pack(side="left")
        l.bind("<Button-1>", lambda e: self.zeige_unter("durchlauf"))
        gui_dialoge.Hinweis(l, "Wechselt zum Unterreiter „Durchlauf“, Karte „Feste Tags & Ort je Ordner“.")
        self.ki_feste_tags_link = l                                    # für Tests
        tk.Label(hinweis, text=" gehen als Hinweis an die KI.", font=schrift, fg=gui_stil.AKZENT_DUNKEL,
                 bg=gui_stil.AKZENT_HELL, padx=0, pady=0).pack(side="left")

        # Regeln und Hauptkategorien NEBENEINANDER (Nutzer 27.11.2026: „nebeneinander!“), Beschriftung darüber
        g = self.gruppe(seite, "Inhaltliche Regeln für die KI", 1, 0)
        g.columnconfigure(0, weight=1)
        g.columnconfigure(1, weight=0)
        self.feld_oben(g, "PROMPT_REGELN", 0, werte, beschriftung="Eigene Regeln (eine pro Zeile)")
        self.baue_bibliotheks_zeile(g, 2, "regeln", spalten=1)
        g = self.gruppe(seite, "Hauptkategorien", 1, 1)
        g.columnconfigure(0, weight=1)
        g.columnconfigure(1, weight=0)
        g.rowconfigure(1, weight=1)                                    # Feld so hoch wie die Karte daneben
        self.feld_oben(g, "HAUPTKATEGORIEN", 0, werte,
                       beschriftung="Mit Komma getrennt – die KI nimmt 1–2 davon, wenn sie eindeutig passen")

    def baue_technik(self, seite, werte):
        """Schritt 152: Einmal-Einstellungen auf der Seite „Technik & System“ (vorher Reiter „KI-Einstellungen“)."""
        g = self.gruppe(seite, "KI-Server & Modell-Parameter", 0, "voll")
        g.columnconfigure(1, weight=0)
        # Schritt 176 (Nutzer 28.11.2026: „LM Studio/Ollama/ohne KI“): Auswahl des KI-Servers
        sz = ttk.Frame(g)
        sz.grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, gui_stil.px(4)))
        l = ttk.Label(sz, text="KI-Server:")
        l.pack(side="left", padx=(0, gui_stil.px(10)))
        hilfe = next(f[3] for f in gui_einstellungen.FELDER if f[0] == "KI_SERVER")
        gui_dialoge.Hinweis(l, hilfe)
        self.vars["KI_SERVER"] = tk.StringVar(value=werte.get("KI_SERVER") or "lmstudio")
        self.ki_server_knoepfe = {}
        for wert, text in (("lmstudio", "LM Studio"), ("ollama", "Ollama"),
                           ("aus", "Ohne KI (Gesichter, Tag-Editor, Werkzeuge)")):
            rb = ttk.Radiobutton(sz, text=text, value=wert, variable=self.vars["KI_SERVER"],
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
        g = self.gruppe(seite, "Pfade", 1, "voll")
        self.pfad_zeile(g, 0, "EXIFTOOL_ORDNER", werte, gui_einstellungen.BESCHRIFTUNG["EXIFTOOL_ORDNER"] + ":")
        # Sicherungsordner: dasselbe Feld wie unter „Sicherungen“ (gleiche Variable, beide Stellen gleich)
        l = ttk.Label(g, text="Sicherungsordner:")
        l.grid(row=1, column=0, sticky="w", pady=3)
        e = ttk.Entry(g, textvariable=self.vars["SICHERUNG_ORDNER"])
        e.grid(row=1, column=1, sticky="ew", padx=6, pady=3)
        for t in (e, l):
            gui_dialoge.Hinweis(t, "Dasselbe Feld wie unter „Sicherungen“ – hier nur zur Übersicht aller Pfade.")
        k = ttk.Button(g, text="Durchsuchen ...", command=lambda: self._ordner_waehlen("SICHERUNG_ORDNER",
                                                                                      "Sicherungsordner"))
        k.grid(row=1, column=2, sticky="ew")
        ttk.Label(g, text="Bibliotheken:").grid(row=2, column=0, sticky="w", pady=3)
        b = ttk.Entry(g, takefocus=0)                    # nur Anzeige (fester Ort) - grau, Schritt 172
        b.insert(0, ft.BIBLIOTHEK_ORDNER or "")
        b.state(["readonly"])
        gui_dialoge.Hinweis(b, "Fester Ort in Ihrem Benutzerordner – nicht änderbar. „Öffnen“ zeigt die Dateien.")
        b.grid(row=2, column=1, sticky="ew", padx=6, pady=3)
        self.bibliothek_pfad_feld = b
        k = ttk.Button(g, text="Öffnen", command=self.bibliotheken_oeffnen)
        k.grid(row=2, column=2, sticky="ew")
        gui_dialoge.Hinweis(k, "Öffnet den Ordner mit den Bibliotheken (Textdateien: Synonyme, unerwünschte Tags, KI-Regeln, "
                   "Schutzliste). Bearbeiten mit jedem Texteditor; wirkt ab dem nächsten Lauf.")
        # Schritt 165 (Nutzer 28.11.2026: „kann man hier ‚Standard setzen‘ einbauen?“): Vorgabe mit einem Klick zurück
        self.standard_knoepfe = {}
        for zeile, schl, hilfe in (
                (0, "EXIFTOOL_ORDNER", "Feld leeren: das ExifTool neben dem Programm (bzw. im Windows-Suchpfad) verwenden."),
                (1, "SICHERUNG_ORDNER", "Vorgabe eintragen: {wert}\n(außerhalb von OneDrive - Sicherungen werden nicht "
                                        "mit hochgeladen). Bisherige Sicherungen bleiben, wo sie sind.")):
            wert = gui_einstellungen.STANDARD.get(schl, "")
            k = ttk.Button(g, text="Standard", command=lambda s=schl, w=wert: self.vars[s].set(w))
            k.grid(row=zeile, column=3, sticky="ew", padx=(6, 0))
            gui_dialoge.Hinweis(k, hilfe.format(wert=wert))
            self.standard_knoepfe[schl] = k

    def _ordner_waehlen(self, k, titel):
        aktuell = self.vars[k].get()
        start = aktuell if os.path.isdir(aktuell) else os.path.expanduser("~")
        gewaehlt = filedialog.askdirectory(initialdir=start, title=titel)
        if gewaehlt:
            self.vars[k].set(os.path.normpath(gewaehlt))

    # ---------- Bibliotheken (Reiter "Schlagwörter" und "KI-Einstellungen") ----------
    def baue_bibliotheks_zeile(self, seite, zeile, art="vokabular", spalten=3, extra=None):
        """art 'vokabular' = Synonyme, Marken, unerwünschte Tags; 'regeln' = Regeln für die KI.
        Kompakt in EINER Zeile (Nutzer 27.11.2026: „ohne scrollen“): „Bibliotheken: 6 Dateien ⓘ [Bibliotheken öffnen]“,
        die Einzelheiten (Dateinamen, Anzahl Einträge) stehen im Hinweis beim Darüberfahren. extra = weitere Knöpfe
        (Text, Befehl, Hinweis) links neben „Bibliotheken öffnen“."""
        rahmen = ttk.Frame(seite)
        rahmen.grid(row=zeile, column=0, columnspan=spalten, sticky="ew", pady=(6, 0))
        ttk.Label(rahmen, text="Bibliotheken:").pack(side="left")
        info = ttk.Label(rahmen, text="", foreground="#1A3358", cursor="question_arrow")
        info.pack(side="left", padx=(6, 0))
        info.hinweis = gui_dialoge.Hinweis(info, "")
        k = ttk.Button(rahmen, text="Bibliotheken öffnen", command=self.bibliotheken_oeffnen)
        k.pack(side="right")
        gui_dialoge.Hinweis(k, "Öffnet den Ordner mit den Bibliotheken (Textdateien). Bearbeiten mit jedem Texteditor; weitere "
                   ".txt-Dateien, z. B. von anderen Nutzern oder in einer anderen Sprache, einfach hineinlegen. "
                   "Wirkt ab dem nächsten Lauf.")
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
                return "1 Datei" if n == 1 else f"{ft_zahlen.zahl(n)} Dateien"
            n_regeln = len(info["regeln"])
            # (kurzer Text in der Zeile, Einzelheiten im Hinweis)
            texte = {
                "vokabular": (f"{dateien(len(vokabular))}  ⓘ",
                              f"{dateien(len(vokabular))}: {', '.join(vokabular) or '-'} – eigene Einträge in den "
                              f"Feldern haben Vorrang.\n\n"
                              f"{ft_zahlen.zahl(len(syn))} Synonyme und Marken, "
                              f"{ft_zahlen.zahl(len(unerw))} unerwünschte Wörter, {ft_zahlen.zahl(info.get('eigene', 0))} eigene Synonyme, "
                              f"{ft_zahlen.zahl(info.get('bekannt', 0))} bekannte Wörter, "
                              f"{ft_zahlen.zahl(info.get('geschuetzt', 0))} geschützte Tags."),
                "regeln": (f"{dateien(len(info['regel_dateien']))} · "
                           f"{'1 Regel' if n_regeln == 1 else ft_zahlen.zahl(n_regeln) + ' Regeln'}  ⓘ",
                           f"{dateien(len(info['regel_dateien']))}: {', '.join(info['regel_dateien']) or '-'}\n\n"
                           f"{ft_zahlen.zahl(n_regeln)} Regeln für die KI – die eigenen Regeln oben kommen dazu."),
            }
        except OSError as e:
            fehler = f"Bibliotheken nicht lesbar ({e}) - es gelten die eingebauten Listen."
            texte = {"vokabular": ("nicht lesbar  ⓘ", fehler), "regeln": ("nicht lesbar  ⓘ", fehler)}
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
        gui_system.oeffne(ft.BIBLIOTHEK_ORDNER)
        self.bibliothek_aktualisieren()

    def synonyme_in_bibliothek(self):
        """Schritt 80: eigene Synonyme aus dem (kleinen) Feld in die Bibliothek Eigene_Synonyme.txt übertragen."""
        text = self.vars["TAG_SYNONYME"].get("1.0", "end").strip()
        if not text:
            messagebox.showinfo(gui_einstellungen.TITEL, "Im Feld „Eigene Synonyme“ steht nichts zum Übernehmen.\n\nEinträge in der "
                                       "Bibliothek „Eigene_Synonyme.txt“ bearbeiten: „Bibliotheken öffnen“.")
            return None
        try:
            eintraege = gui_einstellungen.einlesen("TAG_SYNONYME", "synonyme", text)
        except ValueError as e:
            messagebox.showerror(gui_einstellungen.TITEL, str(e))
            return None
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showwarning(gui_einstellungen.TITEL, "Es ist kein Bibliotheks-Ordner eingestellt.")
            return None
        n = ft_zahlen.zahl(len(eintraege))
        if not messagebox.askyesno(gui_einstellungen.TITEL, f"{n} eigene(s) Synonym(e) in die Bibliothek „Eigene_Synonyme.txt“ übernehmen?"
                                          f"\n\nSie gelten dort genauso (genau so geschrieben, mit Vorrang). Das Feld "
                                          f"wird danach geleert. Vorher werden die Einstellungen und die Bibliothek "
                                          f"automatisch gesichert."):
            return None
        try:
            gui_einstellungen.auto_sicherung(self.werte(), self.einstellungs_pfad)
            sicherung = os.path.join(gui_einstellungen.auto_sicherungs_ordner(self.einstellungs_pfad),
                                     time.strftime("Eigene_Synonyme_%Y-%m-%d_%H-%M-%S.txt"))
            neu, ersetzt = ft.uebernimm_eigene_synonyme(ft.BIBLIOTHEK_ORDNER, eintraege, sicherung)
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, f"Übernehmen nicht möglich:\n{e}\n\nDas Feld bleibt unverändert.")
            return None
        self.vars["TAG_SYNONYME"].delete("1.0", "end")
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.bibliothek_aktualisieren()
        messagebox.showinfo(gui_einstellungen.TITEL, f"{ft_zahlen.zahl(neu)} Synonym(e) in „Eigene_Synonyme.txt“ übernommen"
                                   + (f" ({ft_zahlen.zahl(ersetzt)} gleichnamige(r) Eintrag/Einträge dort ersetzt)"
                                      if ersetzt else "") + ".")
        return neu

    def geschuetzte_in_bibliothek(self):
        """Umbau-Schritt 4: geschützte Tags aus dem (kleinen) Feld in die Bibliothek „Geschuetzte_Tags.txt“ übertragen -
        wie die eigenen Synonyme (Schritt 80). Vorher werden Einstellungen und Bibliothek gesichert."""
        text = self.vars["GESCHUETZTE_TAGS"].get("1.0", "end").strip()
        if not text:
            messagebox.showinfo(gui_einstellungen.TITEL, "Im Feld „Geschützte Tags“ steht nichts zum Übernehmen.\n\n"
                                                         "Einträge in der Bibliothek „Geschuetzte_Tags.txt“ bearbeiten: "
                                                         "„Bibliotheken öffnen“.")
            return None
        tags, gesehen = [], set()                      # Schreibweise wie eingetippt (das Feld selbst merkt sie klein)
        for t in (s.strip() for s in text.replace("\n", ",").split(",")):
            if t and t.lower() not in gesehen:
                gesehen.add(t.lower())
                tags.append(t)
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showwarning(gui_einstellungen.TITEL, "Es ist kein Bibliotheks-Ordner eingestellt.")
            return None
        if not messagebox.askyesno(gui_einstellungen.TITEL, f"{ft_zahlen.zahl(len(tags))} geschützte(n) Tag(s) in die "
                                   f"Bibliothek „Geschuetzte_Tags.txt“ übernehmen?\n\nSie gelten dort genauso. Das Feld "
                                   f"wird danach geleert. Vorher werden die Einstellungen und die Bibliothek "
                                   f"automatisch gesichert."):
            return None
        try:
            gui_einstellungen.auto_sicherung(self.werte(), self.einstellungs_pfad)
            ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
            quelle = os.path.join(ft.BIBLIOTHEK_ORDNER, ft.GESCHUETZTE_DATEI)
            if os.path.isfile(quelle):
                import shutil
                shutil.copy2(quelle, os.path.join(gui_einstellungen.auto_sicherungs_ordner(self.einstellungs_pfad),
                                                  time.strftime("Geschuetzte_Tags_%Y-%m-%d_%H-%M-%S.txt")))
            neu = sum(1 for t in tags if ft.setze_schutz(ft.BIBLIOTHEK_ORDNER, t, True))
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, f"Übernehmen nicht möglich:\n{e}\n\nDas Feld bleibt unverändert.")
            return None
        self.vars["GESCHUETZTE_TAGS"].delete("1.0", "end")
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.bibliothek_aktualisieren()
        schon = len(tags) - neu
        messagebox.showinfo(gui_einstellungen.TITEL, f"{ft_zahlen.zahl(neu)} Tag(s) in „Geschuetzte_Tags.txt“ übernommen"
                            + (f" ({ft_zahlen.zahl(schon)} stand(en) dort schon)" if schon else "") + ".")
        return neu
