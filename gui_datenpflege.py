"""Fotiqueta: Hauptfenster - Einstellungen sichern/laden, neue Vorgaben, Umzug (Alles exportieren/importieren), Nach Updates suchen,
Beispielfotos herunterladen/löschen (Schritt 296).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 275 ein eigenes Modul (vorher in gui_haupt.py). Namen anderer Module
werden als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen. Die Texte stehen weiter in sprachen\\<kürzel>\\haupt.json.
"""
import os
import time
import threading
import Fotiqueta_kern as ft
import ft_sprache                      # Texte des Hauptfensters (sprachen\<kürzel>\haupt.json)
import ft_inhalt                       # Schritt 239: Felder je Sprache der Tags
import ft_zahlen                       # Schritt 296: Anzahl/Größe der Beispielfotos mit Tausenderpunkt
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_stil
import gui_texte
import ft_beispielfotos                # Schritt 296: Beispielfotos (Ablauf ohne Fenster dort)


def _hd_text(*pfad, **werte):
    """Schritt 275 (Regel 8): Texte des Hauptfensters (sprachen\\<sprache>\\haupt.json), eigener Name je Modul."""
    return ft_sprache.text("haupt", *pfad, **werte)


class Datenpflege:
    """Einstellungen sichern/laden, neue Vorgaben, Umzug (Alles exportieren/importieren), Nach Updates suchen.

    Teil des Hauptfensters: App erbt davon (Schritt 275 aus gui_haupt.py ausgelagert)."""

    def vorgaben_melden(self):
        """Schritt 206: still übernommene neue Vorgaben nennen und für selbst geänderte Werte nachfragen. Rückgabe:
        True = neue Vorgaben übernommen, False = eigene behalten, None = nur gemeldet."""
        uebernommen, neue = getattr(self, "vorgaben_meldung", ([], []))
        if not uebernommen and not neue:
            return None
        t = lambda schl, **w: ft_sprache.text("einstellungen", "vorgaben", schl, **w)
        kurz = lambda w: (str(w)[:60] + "…") if len(str(w)) > 60 else str(w)

        def feld_name(k):
            # Schritt 254 (Code-Prüfung): „HAUPTKATEGORIEN@en“ -> „Hauptkategorien (English)“ statt des Rohschlüssels
            basis, _, s = k.partition("@")
            name = gui_einstellungen.BESCHRIFTUNG.get(basis, basis).rstrip(":")
            return f"{name} ({dict(ft_inhalt.namen()).get(s, s)})" if s else name
        zeile = lambda k, alt, neu: t("zeile", feld=feld_name(k), alt=kurz(alt), neu=kurz(neu))
        teile = []
        if uebernommen:
            teile += [t("uebernommen")] + [zeile(*u) for u in uebernommen] + [t("sicherung"), ""]
        if neue:
            teile += [t("frage")] + [zeile(*n) for n in neue]
        optionen = [(t("ja"), True), (t("nein"), False)] if neue else [(t("ok"), None)]
        antwort = gui_dialoge.waehle_knopf(self.root, "\n".join(teile).strip(), optionen, kopf=t("kopf"),
                                           kopf_farbe=gui_system.OK_GRUEN, symbol="information", fokus=0)
        if neue and antwort:
            for k, _, neu in neue:
                # Schritt 254 (Code-Prüfung): Felder je Tag-Sprache - die Vorgabe gehört zu IHRER Sprache. Zeigt das
                # Feld gerade eine andere Sprache, kommt sie in die gemerkten Werte (vorher landete die deutsche
                # Vorgabe im Feld der gewählten Sprache, und „…@en“ wurde still übersprungen)
                basis, _, s = k.partition("@")
                if basis in gui_einstellungen.JE_TAG_SPRACHE and hasattr(self, "sprach_werte"):
                    self.werte()                                   # Feld in die gemerkten Werte übernehmen
                    if (s or ft_inhalt.RUECKFALL) != self.vars["TAG_SPRACHE"].get():
                        self.sprach_werte[k] = neu
                        continue
                    k = basis
                v = self.vars.get(k)
                if v is None:
                    continue
                if isinstance(v, tk.Text):
                    v.delete("1.0", "end")
                    v.insert("1.0", neu)
                else:
                    v.set(neu)
        if neue or uebernommen:            # gespeichert wird mit den jetzigen Vorgaben -> nicht noch einmal fragen
            gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.vorgaben_meldung = ([], [])
        return bool(antwort) if neue else None

    def standardwerte(self):
        if not messagebox.askyesno(gui_einstellungen.TITEL, _hd_text("zuruecksetzen", "frage"), icon="warning"):
            return
        try:
            gesichert = gui_einstellungen.auto_sicherung(self.werte(), self.einstellungs_pfad)
        except OSError as e:
            if not messagebox.askyesno(gui_einstellungen.TITEL, _hd_text("zuruecksetzen", "sicherung_fehler", fehler=e),
                                       icon="warning"):
                return
            gesichert = None
        std = dict(gui_einstellungen.STANDARD)
        std["BILD_ORDNER"] = self.vars["BILD_ORDNER"].get()
        std["MODELL"] = self.vars["MODELL"].get()
        if "SPRACHE" in self.vars:                       # Schritt 235: eine gerade gewählte Sprache bleibt
            std["SPRACHE"] = self.vars["SPRACHE"].get()
        for k in ("TAG_SPRACHE", "TAG_SPRACHE_FOLGT"):    # Schritt 239/250: Sprache der Tags = eigene Wahl, bleibt
            if k in self.vars:
                std[k] = self.vars[k].get()
        self.setze_werte(std)
        if gesichert:
            messagebox.showinfo(gui_einstellungen.TITEL, _hd_text("zuruecksetzen", "fertig", pfad=gesichert))

    def einstellungen_sichern(self):
        vorschlag = time.strftime("Fotiqueta_Einstellungen_%Y-%m-%d.json")
        start = gui_system.download_ordner()                 # Schritt 174: Vorschlag „Downloads“
        pfad = filedialog.asksaveasfilename(
            title=_hd_text("sichern", "titel"), initialfile=vorschlag,
            initialdir=start if os.path.isdir(start) else os.path.expanduser("~"),
            defaultextension=".json", filetypes=[(_hd_text("dateitypen", "einstellungen"), "*.json"),
                                                 (_hd_text("dateitypen", "alle"), "*.*")])
        if not pfad:
            return
        try:
            gui_einstellungen.exportiere_einstellungen(self.werte(), pfad)
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, _hd_text("sichern", "fehler", fehler=e))
            return
        messagebox.showinfo(gui_einstellungen.TITEL, _hd_text("sichern", "fertig", pfad=pfad))

    def netzwerk_fragen(self, werte, netzwerk):
        """Schritt 255 (Sicherheit): Netzwerkordner aus einer geladenen/importierten Datei erst nach Rückfrage."""
        if netzwerk and messagebox.askyesno(
                gui_einstellungen.TITEL, _hd_text("import", "netzwerk_frage", anzahl=len(netzwerk), liste="\n".join(
                    f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {v}" for k, v in netzwerk.items())),
                icon="warning", default="no"):
            werte.update(netzwerk)

    def einstellungen_laden(self, pfad=None):
        if pfad is None:
            ordner = gui_system.download_ordner()     # Schritt 256: wie „Einstellungen sichern“ (vorher Sicherungsordner)
            pfad = filedialog.askopenfilename(
                title=_hd_text("laden", "titel"),
                initialdir=ordner if os.path.isdir(ordner) else os.path.expanduser("~"),
                filetypes=[(_hd_text("dateitypen", "einstellungen"), "*.json"), (_hd_text("dateitypen", "alle"), "*.*")])
        if not pfad:
            return False
        try:
            neu = gui_einstellungen.importiere_einstellungen(pfad)
        except ValueError as e:
            messagebox.showerror(gui_einstellungen.TITEL, str(e))
            return False
        if not messagebox.askyesno(gui_einstellungen.TITEL, _hd_text("laden", "frage", pfad=pfad)):
            del gui_einstellungen.OFFENE_UMSTELLUNG[:]   # Schritt 257: „Nein“ - Bibliotheken bleiben unberührt
            return False
        gui_einstellungen.uebernimm_offene_umstellung(neu)   # Schritt 257: erst jetzt Bibliotheken umstellen
        neu["BILD_ORDNER"] = self.vars["BILD_ORDNER"].get()
        neu["MODELL"] = self.vars["MODELL"].get()
        if "SPRACHE" in self.vars:                       # Schritt 235: Sprache wechselt nur über ihr eigenes Feld
            neu["SPRACHE"] = self.vars["SPRACHE"].get()
        for k in ("TAG_SPRACHE", "TAG_SPRACHE_FOLGT"):    # Schritt 239/250: ebenso die Sprache der Tags
            if k in self.vars:
                neu[k] = self.vars[k].get()
        # Schritt 255 (Sicherheit): fremde Dateien geprüft wie beim Import - die eigenen automatischen Sicherungen nicht
        # (sie sollen nach „Zurücksetzen“ alles zurückbringen)
        nicht, netzwerk = ([], {}) if gui_einstellungen.ist_eigene_sicherung(pfad, self.einstellungs_pfad) \
            else gui_einstellungen.schuetze_fremde_werte(neu, self.werte())
        self.netzwerk_fragen(neu, netzwerk)
        self.setze_werte(neu)
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        text = _hd_text("laden", "fertig")
        if nicht:
            text += ("\n\n" + _hd_text("import", "nicht_uebernommen") + "\n"
                     + "\n".join(f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {v}" for k, v in nicht))
        (messagebox.showwarning if nicht else messagebox.showinfo)(gui_einstellungen.TITEL, text)
        return True

    # ---------- Umzug auf einen neuen Rechner (Schritt 173) ----------
    def _gesichter_daten_vorhanden(self):
        o = ft.daten_ordner()
        return os.path.isdir(o) and any(n for _, _, ns in os.walk(o) for n in ns)

    def _im_hintergrund(self, titel, arbeit):
        """Schritt 175: längere Arbeit (Export/Import mit vielen Gesichtsbildern) in einem Thread - das Fenster bleibt
        ansprechbar (vorher „Keine Rückmeldung“), ein kleiner Dialog mit Balken sperrt solange das Hauptfenster.
        Rückgabe (ergebnis, fehler)."""
        erg = {}

        def lauf():
            try:
                erg["wert"] = arbeit()
            except BaseException as e:       # jede Ausnahme melden (vorher blieben manche still)
                erg["fehler"] = e
        import gc
        gc.collect()                         # alten Tk-Müll hier aufräumen, nicht im Hintergrund-Thread
        t = threading.Thread(target=lauf, daemon=True)
        t.start()
        d = tk.Toplevel(self.root)
        d.title(gui_einstellungen.TITEL)
        d.resizable(False, False)
        d.protocol("WM_DELETE_WINDOW", lambda: None)              # nicht mittendrin schließen
        ttk.Label(d, text=titel, padding=(gui_stil.px(18), gui_stil.px(14), gui_stil.px(18), gui_stil.px(6))).pack()
        balken = ttk.Progressbar(d, mode="indeterminate", length=gui_stil.px(320))
        balken.pack(padx=gui_stil.px(18), pady=(0, gui_stil.px(16)))
        balken.start(15)
        try:
            d.transient(self.root)
            gui_dialoge.fenster_mittig(d, self.root)
            gui_dialoge.dialog_vorne_halten(d, self.root)  # externe Prüfung 15.12.2026: Schritt-145-Schutz
        except tk.TclError:
            pass
        fertig = tk.BooleanVar(master=d, value=False)

        def pruefen():
            if t.is_alive():
                d.after(100, pruefen)
            else:
                fertig.set(True)
        d.after(100, pruefen)
        d.wait_variable(fertig)
        try:
            d.destroy()
        except tk.TclError:
            pass
        return erg.get("wert"), erg.get("fehler")

    def alles_exportieren(self, pfad=None, mit_gesichter=None):
        """Alles für einen neuen Rechner in EINE ZIP: Einstellungen, Bibliotheken, Tag-Editor, auf Wunsch Gesichter."""
        if self.lauf.laeuft():                # Schritt 175: nicht während Lernen/Suchen die Gesichter-Daten kopieren
            messagebox.showwarning(gui_einstellungen.TITEL, _hd_text("aufgabe_laeuft"))
            return None
        if mit_gesichter is None:
            mit_gesichter = False
            if self._gesichter_daten_vorhanden():
                wahl = gui_dialoge.waehle_knopf(
                    self.root, _hd_text("export", "frage"),
                    [(_hd_text("export", "mit"), "mit"), (_hd_text("export", "ohne"), "ohne"),
                     (ft_sprache.text("allgemein", "abbrechen"), None)],
                    kopf=_hd_text("export", "kopf"), symbol="question", fokus=1)
                if wahl is None:
                    return None
                mit_gesichter = wahl == "mit"
        if pfad is None:
            start = gui_system.download_ordner()                 # Schritt 174: Vorschlag „Downloads“
            pfad = filedialog.asksaveasfilename(
                title=_hd_text("export", "titel"),
                initialfile=time.strftime("Fotiqueta_Export_%Y-%m-%d.zip"),
                initialdir=start if os.path.isdir(start) else os.path.expanduser("~"),
                defaultextension=".zip", filetypes=[(_hd_text("dateitypen", "export"), "*.zip"),
                                                    (_hd_text("dateitypen", "alle"), "*.*")])
            if not pfad:
                return None
        werte = self.werte()
        gui_einstellungen.speichere_einstellungen(werte, self.einstellungs_pfad)
        info, fehler = self._im_hintergrund(_hd_text("export", "warten"), lambda: gui_einstellungen.exportiere_alles(
            werte, pfad, mit_gesichter=mit_gesichter))
        if fehler is not None:
            messagebox.showerror(gui_einstellungen.TITEL, _hd_text("export", "fehler", fehler=fehler))
            return None
        teile = [_hd_text("export", "einstellungen"), _hd_text("export", "bibliotheken", anzahl=info["bibliotheken"])]
        if info["tag_editor"]:
            teile.append(_hd_text("export", "tageditor"))
        if info["gesichter"]:
            teile.append(_hd_text("export", "gesichter", anzahl=info["gesichter"]))
        if info.get("tiere"):                                   # Schritt 192
            teile.append(_hd_text("export", "tiere", anzahl=info["tiere"]))
        messagebox.showinfo(gui_einstellungen.TITEL, _hd_text("export", "fertig", pfad=pfad, teile=", ".join(teile)))
        return info

    def alles_importieren(self, pfad=None, bestaetigt=False):
        """Umzugs-ZIP einspielen - vorher wird der bisherige Stand gesichert; fehlende Pfade werden genannt."""
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _hd_text("aufgabe_laeuft"))
            return None
        offen = [f for f in (getattr(self, "gesichter_fenster", None), getattr(self, "tageditor_fenster", None),
                             getattr(self, "tiere_fenster", None))
                 if f is not None and not getattr(f, "geschlossen", False) and f.fenster.winfo_exists()]
        if offen:
            messagebox.showwarning(gui_einstellungen.TITEL, _hd_text("import", "fenster_offen"))
            return None
        if pfad is None:
            start = gui_system.download_ordner()                 # Schritt 174: Vorschlag „Downloads“
            pfad = filedialog.askopenfilename(
                title=_hd_text("import", "titel"),
                initialdir=start if os.path.isdir(start) else os.path.expanduser("~"),
                filetypes=[(_hd_text("dateitypen", "export"), "*.zip"), (_hd_text("dateitypen", "alle"), "*.*")])
            if not pfad:
                return None
        try:
            kopf = gui_einstellungen.lies_umzug(pfad)
        except ValueError as e:
            messagebox.showerror(gui_einstellungen.TITEL, str(e))
            return None
        kopf = {k: str(v) if not isinstance(v, bool) else v for k, v in kopf.items()}   # nur zur Anzeige
        if not bestaetigt and not messagebox.askyesno(
                gui_einstellungen.TITEL, _hd_text(
                    "import", "frage", pfad=pfad, version=kopf.get("fotiqueta", "?"), erstellt=kopf.get("erstellt", "?"),
                    gesichter=_hd_text("import", "mit_gesichter") if kopf.get("mit_gesichter") else "",
                    # Schritt 199 (Code-Prüfung): klar sagen, dass ALLE Tier-Daten dieses Rechners ersetzt werden
                    tiere=_hd_text("import", "mit_tieren") if kopf.get("mit_tieren") else "")):
            return None
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        ergebnis, fehler = self._im_hintergrund(_hd_text("import", "warten"), lambda: gui_einstellungen.importiere_alles(
            pfad, self.einstellungs_pfad))
        if fehler is not None:
            # Schritt 175: Prüf- und Lesefehler ändern nichts (alles wird erst in einen Zwischenordner entpackt). Ging
            # beim Einspielen selbst etwas schief, gilt der Stand auf der Platte - die Oberfläche übernimmt ihn, damit
            # das Speichern beim Beenden ihn nicht mit alten Werten überschreibt.
            if not isinstance(fehler, ValueError):
                self.setze_werte(gui_einstellungen.lade_einstellungen(self.einstellungs_pfad))
            messagebox.showerror(gui_einstellungen.TITEL, _hd_text("import", "fehler", fehler=fehler)
                                 + ("" if isinstance(fehler, ValueError) else _hd_text("import", "fehler_zusatz")))
            return None
        werte, info = ergebnis
        # Schritt 254 (Code-Prüfung): wie „Einstellungen laden“ - Programmsprache und Sprache der Tags bleiben die
        # dieses Rechners (vorher übernahm der Import sie still aus der ZIP: Tags plötzlich englisch, Oberfläche
        # nach dem Neustart spanisch)
        werte = dict(werte)
        for k in ("SPRACHE", "TAG_SPRACHE", "TAG_SPRACHE_FOLGT"):
            if k in self.vars:
                werte[k] = self.vars[k].get()
        if info.get("netzwerk"):                                  # Schritt 255 (Sicherheit)
            self.netzwerk_fragen(werte, info["netzwerk"])
            info = dict(info, fehlend=gui_einstellungen.fehlende_ordner(werte))   # nach der Antwort neu
        self.setze_werte(werte)
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        try:
            self.bibliothek_aktualisieren()
        except Exception:
            pass
        self.gesichter_status_zeigen(erzwingen=True)
        self.tiere_status_zeigen(erzwingen=True)                # Schritt 192
        text = (_hd_text("import", "uebernommen", anzahl=info["bibliotheken"])
                + (_hd_text("import", "gesichter", anzahl=info["gesichter"]) if info["gesichter"] else "")
                + (_hd_text("import", "tiere", anzahl=info["tiere"]) if info.get("tiere") else "") + ".")
        if info["fehlend"]:
            text += ("\n\n" + _hd_text("import", "fehlend") + "\n"
                     + "\n".join(f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {p}" for k, p in info["fehlend"])
                     + "\n\n" + _hd_text("import", "fehlend_hilfe"))
        if info.get("nicht_uebernommen"):
            text += ("\n\n" + _hd_text("import", "nicht_uebernommen") + "\n"
                     + "\n".join(f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {v}" for k, v in info["nicht_uebernommen"]))
        text += "\n\n" + _hd_text("import", "vorher", pfad=info["sicherung"])
        try:
            self.sicherungen_zahl_zeigen()                 # anderer Sicherungsordner möglich
        except Exception:
            pass
        (messagebox.showwarning if info["fehlend"] or info.get("nicht_uebernommen") else messagebox.showinfo)(
            gui_einstellungen.TITEL, text)
        return info

    def nach_updates_suchen(self):
        """Nur auf Klick: neueste Version bei GitHub abfragen (im Hintergrund, das Fenster bleibt bedienbar)."""
        if getattr(self, "update_pruefung_laeuft", False):
            return
        self.update_pruefung_laeuft = True
        ergebnis = {}

        def holen():
            try:
                ergebnis["online"], ergebnis["adresse"] = gui_system.neueste_version_online()
            except Exception as e:
                ergebnis["fehler"] = e

        def zeigen():
            if thread.is_alive():
                self.root.after(200, zeigen)
                return
            self.update_pruefung_laeuft = False
            seite = ft.PROJEKT_URL + "/releases"
            if "fehler" in ergebnis:
                if messagebox.askyesno(gui_einstellungen.TITEL, _hd_text("updates_fehler", fehler=ergebnis["fehler"])):
                    gui_system.oeffne_adresse(seite)
                return
            neuer, text = gui_system.update_meldung(ft.VERSION, ergebnis["online"])
            if neuer:
                if messagebox.askyesno(gui_einstellungen.TITEL, text):
                    gui_system.oeffne_adresse(ergebnis["adresse"])
            else:
                messagebox.showinfo(gui_einstellungen.TITEL, text)

        thread = threading.Thread(target=holen, daemon=True)
        thread.start()
        self.root.after(200, zeigen)

    beispielfotos_basis = None         # Schritt 296: Ordner über den Beispielfotos (None = „Dokumente“; Tests: Temp)

    def beispielfotos_knoepfe_zeigen(self):
        """Schritt 296: „Beispielfotos löschen …“ nur, wenn der Ordner da ist (sonst ausgegraut)."""
        knopf = getattr(self, "programm_knoepfe", {}).get("beispiel_loeschen")
        if knopf is not None:
            knopf.sperren(not ft_beispielfotos.vorhanden(ft_beispielfotos.ziel_ordner(self.beispielfotos_basis)))

    def beispielfotos_holen(self):
        """Schritt 296 (Nutzer 08.12.2026): Beispielfotos von GitHub holen - Rückfrage, Laden mit Prüfsumme und
        Entpacken im Hintergrund (ft_beispielfotos.holen), danach auf Wunsch gleich als Bilderordner. Sind sie schon
        da: öffnen oder neu holen (der alte Ordner kommt in den Papierkorb). Rückgabe: Ordner oder None."""
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _hd_text("aufgabe_laeuft"))
            return None
        bf = ft_beispielfotos
        ziel = bf.ziel_ordner(self.beispielfotos_basis)
        ordner_teil = ("ordner", (_hd_text("beispielfotos", "ordner", ordner=gui_texte.kurzer_pfad(ziel, 2)), ziel))
        if bf.vorhanden(ziel):
            kopf = _hd_text("beispielfotos", "vorhanden_kopf")
            abschnitte = [("info", _hd_text("beispielfotos", "vorhanden_text")), ordner_teil]
            wahl = gui_dialoge.waehle_knopf(
                self.root, gui_dialoge.abschnitte_text(kopf, abschnitte),
                [(_hd_text("beispielfotos", "ordner_oeffnen"), "oeffnen"), (_hd_text("beispielfotos", "neu"), "neu"),
                 (ft_sprache.text("allgemein", "abbrechen"), None)],
                kopf=kopf, kopf_farbe=gui_dialoge.REITER_FARBE, symbol="information", fokus=0, abschnitte=abschnitte,
                primaer=0)
            if wahl == "oeffnen":
                gui_system.oeffne(ziel)
            if wahl != "neu":
                return None
            # Schritt 321 (Code-Prüfung): der alte Ordner kommt erst in den Papierkorb, wenn die neuen Fotos da sind
            # (ft_beispielfotos.holen mit ersetzen=True) - ein gescheiterter Download lässt die alten stehen
        else:
            groesse = ft_zahlen.zahl(round(bf.GROESSE / 1048576))
            if not gui_dialoge.rueckfrage(
                    self.root, _hd_text("beispielfotos", "frage_kopf"),
                    [("info", _hd_text("beispielfotos", "frage_text", anzahl=ft_zahlen.zahl(bf.ANZAHL_FOTOS))),
                     ("punkte", [(True, _hd_text("beispielfotos", "punkt_quelle", groesse=groesse)),
                                 (True, _hd_text("beispielfotos", "punkt_pruefung"))]),
                     ordner_teil],
                    _hd_text("beispielfotos", "ja")):
                return None
        ersetzen = bf.vorhanden(ziel)                       # nur ein echter Beispielordner wird ersetzt
        ergebnis, fehler = self._im_hintergrund(_hd_text("beispielfotos", "warten"),
                                                lambda: bf.holen(self.beispielfotos_basis, ersetzen=ersetzen))
        self.beispielfotos_knoepfe_zeigen()
        if fehler is not None:
            self._beispielfotos_fehler(fehler)
            return None
        ordner, anzahl = ergebnis
        kopf = _hd_text("beispielfotos", "fertig_kopf")
        abschnitte = [("ergebnis", _hd_text("beispielfotos", "fertig_text", anzahl=anzahl,
                                            ordner=gui_texte.kurzer_pfad(ordner, 2))),
                      ("tipp", _hd_text("beispielfotos", "fertig_tipp"))]
        wahl = gui_dialoge.waehle_knopf(
            self.root, gui_dialoge.abschnitte_text(kopf, abschnitte),
            [(_hd_text("beispielfotos", "als_bilderordner"), "bilder"),
             (_hd_text("beispielfotos", "ordner_oeffnen"), "oeffnen"), (_hd_text("beispielfotos", "schliessen"), None)],
            kopf=kopf, kopf_farbe=gui_system.OK_GRUEN, symbol="information", fokus=0, abschnitte=abschnitte, primaer=0,
            oeffnen={"oeffnen": lambda: gui_system.oeffne(ordner)})             # Schritt 401: die Meldung bleibt stehen
        if wahl == "bilder" and not self.lauf.laeuft():
            self.vars["BILD_ORDNER"].set(ordner)
            gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        return ordner

    def beispielfotos_loeschen(self):
        """Schritt 296: Ordner der Beispielfotos nach Rückfrage in den Papierkorb (ft_beispielfotos.loeschen prüft,
        dass es wirklich der Beispielordner ist). Rückgabe True, wenn gelöscht."""
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _hd_text("aufgabe_laeuft"))
            return None
        bf = ft_beispielfotos
        ziel = bf.ziel_ordner(self.beispielfotos_basis)
        if not bf.vorhanden(ziel):
            self.beispielfotos_knoepfe_zeigen()
            messagebox.showinfo(gui_einstellungen.TITEL, _hd_text("beispielfotos", "keine"))
            return None
        if not gui_dialoge.rueckfrage(
                self.root, _hd_text("beispielfotos", "loeschen_kopf"),
                [("info", _hd_text("beispielfotos", "loeschen_text")),
                 ("ordner", (_hd_text("beispielfotos", "ordner", ordner=gui_texte.kurzer_pfad(ziel, 2)), ziel)),
                 ("klein", _hd_text("beispielfotos", "loeschen_sicherung"))],
                _hd_text("beispielfotos", "loeschen_ja")):
            return None
        _, fehler = self._im_hintergrund(_hd_text("beispielfotos", "loeschen_warten"), lambda: bf.loeschen(ziel))
        self.beispielfotos_knoepfe_zeigen()
        if fehler is not None:
            self._beispielfotos_fehler(fehler)
            return None
        messagebox.showinfo(gui_einstellungen.TITEL, _hd_text("beispielfotos", "geloescht"))
        return True

    def _beispielfotos_fehler(self, fehler):
        """Schritt 296: Fehler beim Holen/Löschen der Beispielfotos verständlich melden - Schlüssel aus
        ft_beispielfotos, Netzwerkfehler (auch „nicht gefunden“, solange das Release fehlt) als „nicht erreichbar“."""
        import http.client
        import urllib.error
        if isinstance(fehler, ft_beispielfotos.BeispielfotosFehler):
            text = _hd_text("beispielfotos", "fehler", fehler.schluessel, **fehler.werte)
        elif isinstance(fehler, (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError)):
            text = _hd_text("beispielfotos", "fehler", "verbindung", fehler=fehler)
        else:
            text = _hd_text("beispielfotos", "fehler", "allgemein", fehler=fehler)
        messagebox.showerror(gui_einstellungen.TITEL, text)

    def auto_sicherungen_oeffnen(self):
        ordner = gui_einstellungen.auto_sicherungs_ordner(self.einstellungs_pfad)
        os.makedirs(ordner, exist_ok=True)
        gui_system.oeffne(ordner)
