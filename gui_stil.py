"""Fotiqueta: Stile der Oberfläche: Rollbereich, Reiter, Rahmen, Knöpfe, Statuszeile.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import os
import gui_dialoge
import gui_einstellungen
import ft_zahlen                       # Schritt 435: Tausenderpunkt
import ft_ordnerangaben               # Schritt 355: Punkt im Ordnersymbol (Stand der Ordner-Angaben)
import ft_sprache                      # Schritt 212: Anzeigetexte aus sprachen\<kürzel>\stil.json


# ----------------------------------------------------------------------------------------------------------------
# Fenster
# ----------------------------------------------------------------------------------------------------------------
class RollSeite(ttk.Frame):
    """Reiterseite mit senkrechtem Rollbalken, der nur erscheint, wenn der Inhalt nicht ganz hineinpasst (Schritt 78).
    Inhalt kommt in .inhalt; die Seite verlangt so viel Höhe wie der Inhalt - ist Platz, sieht sie aus wie vorher."""

    def __init__(self, eltern, padding=0):
        super().__init__(eltern)
        grund = ttk.Style().lookup("TFrame", "background") or None
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, **({"background": grund} if grund else {}))
        self.balken = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.balken.set)
        self.inhalt = ttk.Frame(self.canvas, padding=padding)
        self._fenster = self.canvas.create_window(0, 0, window=self.inhalt, anchor="nw")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.inhalt.bind("<Configure>", self._inhalt_geaendert)
        self.canvas.bind("<Configure>", self._groesse_anpassen)
        if not getattr(eltern.winfo_toplevel(), "_rollrad", False):     # Mausrad einmal je Fenster anmelden
            eltern.winfo_toplevel()._rollrad = True
            self.bind_all("<MouseWheel>", RollSeite._rad, add="+")

    def _inhalt_geaendert(self, _e=None):
        b, h = self.inhalt.winfo_reqwidth(), self.inhalt.winfo_reqheight()
        # winfo_pixels statt int(): Tk 9 (Python 3.14) meldet die Startgröße als Maß mit Einheit ("10c")
        px = self.canvas.winfo_pixels
        if px(self.canvas.cget("width")) != b or px(self.canvas.cget("height")) != h:
            self.canvas.configure(width=b, height=h)
        self._groesse_anpassen()

    def _groesse_anpassen(self, _e=None):
        breite, hoehe = self.canvas.winfo_width(), self.canvas.winfo_height()
        noetig = self.inhalt.winfo_reqheight()
        if breite > 1:                               # passt der Inhalt nicht: natürliche Höhe (0), sonst ausfüllen
            self.canvas.itemconfigure(self._fenster, width=breite, height=hoehe if hoehe > noetig else 0)
        self.canvas.configure(scrollregion=(0, 0, max(1, breite), max(hoehe, noetig)))
        self._gemessen = noetig
        self.after_idle(self._nachmessen)            # umbrechende Texte ändern die Höhe erst nach dem Layout
        zu_klein = hoehe > 1 and noetig > hoehe + 1
        if zu_klein and not self.balken.winfo_ismapped():
            self.balken.grid(row=0, column=1, sticky="ns")
        elif not zu_klein and self.balken.winfo_ismapped():
            self.balken.grid_remove()
            self.canvas.yview_moveto(0)

    def _nachmessen(self):
        try:
            if self.inhalt.winfo_reqheight() != getattr(self, "_gemessen", None):
                self._inhalt_geaendert()
        except tk.TclError:
            pass

    def rollbar(self):
        return bool(self.balken.winfo_ismapped())

    @staticmethod
    def _rad(e):
        """Mausrad über einer Reiterseite rollt sie - außer über Elementen, die selbst rollen (Textfelder, Listen)."""
        try:
            w = e.widget.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError, AttributeError):
            return
        selbst_rollend = w is not None and w.winfo_class() in ("Text", "Treeview", "Listbox", "TCombobox")
        while w is not None and not isinstance(w, RollSeite):
            if getattr(w, "_eigenes_rollen", False):    # rollt selbst (z. B. Liste „Gespeicherte Angaben“)
                return
            w = w.master
        if w is None or selbst_rollend or not w.rollbar():
            return
        w.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")


def rad_schritte(e):
    """Externe Prüfung 15.12.2026: Mausrad-Schritte auch für Touchpads mit kleinen Werten (|delta| < 120) - mit
    „-delta // 120“ rollte es in eine Richtung gar nicht und in die andere sprunghaft."""
    return int(-e.delta / 120) or (-1 if e.delta > 0 else 1)


FENSTER_BREITE = 1200                    # Startbreite (wird auf kleinen Bildschirmen begrenzt)


TEILER_MIN_OBEN = 60                     # Schritt 58: Reiterleiste bleibt beim Ziehen sichtbar


TEILER_MIN_UNTEN = 200                   # Startleiste, Statuszeile, Fortschritt und einige Zeilen Ausgabe


REITER_SCHRIFT = ("Segoe UI", 9)         # wie die übrige Oberfläche (vorher 10 - nahm unnötig Breite weg)


REITER_ABSTAND = (12, 5)                 # Innenabstand der Reiter (waagrecht, senkrecht)


def _stil_text(*pfad, **werte):
    """Schritt 212 (Regel 8): Anzeigetext aus sprachen\\<sprache>\\stil.json - beim Laden des Moduls gelesen,
    eine andere Sprache gilt also nach einem Neustart (Phase 3). Schritt 341: auch mit Platzhaltern (vorher ohne -
    „von „{ordner}““ der geerbten Chips warf einen TypeError, die Chips blieben auf dem alten Stand stehen)."""
    return ft_sprache.text("stil", *pfad, **werte)


LAUF_STATUS_UNVOLLSTAENDIG = _stil_text("lauf_unvollstaendig")


MARKIEREN_TEXT, AUFHEBEN_TEXT = _stil_text("alle_markieren"), _stil_text("auswahl_aufheben")   # ein Knopf, Text wechselt


def richte_reiter_stil_ein():
    """Gut erkennbare Reiter: aktiver Reiter dunkel mit weißer, fetter Schrift, die anderen hell abgesetzt.
    Das Windows-Standardthema ignoriert Hintergrundfarben bei Reitern - daher ein eigenes Reiter-Element."""
    st = ttk.Style()
    try:
        st.element_create("Reiter.tab", "from", "default")
    except tk.TclError:                # schon vorhanden (zweites Fenster im selben Programm)
        pass
    st.layout("Reiter.TNotebook.Tab", [("Reiter.tab", {"sticky": "nswe", "children": [
        ("Notebook.padding", {"side": "top", "sticky": "nswe", "children": [
            ("Notebook.label", {"side": "top", "sticky": ""})]})]})])
    st.configure("Reiter.TNotebook.Tab", padding=REITER_ABSTAND, font=REITER_SCHRIFT, background=gui_dialoge.REITER_HELL,
                 foreground="#1A3358", borderwidth=1)
    st.map("Reiter.TNotebook.Tab", background=[("selected", gui_dialoge.REITER_FARBE), ("active", gui_dialoge.REITER_AKTIV_MAUS)],
           foreground=[("selected", "white")], font=[("selected", REITER_SCHRIFT + ("bold",))])


def richte_gruppen_stil_ein():
    """Beschriftete Rahmen der Reiter: Überschrift blau und fett (vom Nutzer im Prototyp abgenommen)."""
    st = ttk.Style()
    st.configure("Gruppe.TLabelframe.Label", font=REITER_SCHRIFT + ("bold",), foreground=gui_dialoge.REITER_FARBE)
    st.configure("Gruppe.TLabelframe", padding=(10, 4, 10, 8))


START_BLAU, START_BLAU_MAUS = gui_dialoge.REITER_FARBE, "#2A62AA"   # blau statt grün - Grün wirkte zu einladend


STOPP_ROT, STOPP_ROT_MAUS = "#C62828", "#D32F2F"


KNOPF_GESPERRT, KNOPF_GESPERRT_TEXT = "#E2E2E2", "#9A9A9A"


def richte_lauf_knoepfe_ein():
    """Start blau, Stoppen rot - aber nur, solange der Knopf bedienbar ist. Gesperrt ist er grau. Da immer genau
    einer der beiden gesperrt ist, ist immer nur EINE Farbe zu sehen. Eigenes Knopf-Element, weil das
    Windows-Standardthema Hintergrundfarben bei Knöpfen ignoriert."""
    st = ttk.Style()
    try:
        st.element_create("Farbknopf.border", "from", "default")
    except tk.TclError:                # schon vorhanden (zweites Fenster im selben Programm)
        pass
    for stil, farbe, maus, gedrueckt in (("Start.TButton", START_BLAU, START_BLAU_MAUS, PRIMAER_GEDRUECKT),
                                         ("Stopp.TButton", STOPP_ROT, STOPP_ROT_MAUS, "#e05a5a")):
        st.layout(stil, [("Farbknopf.border", {"sticky": "nswe", "border": "1", "children": [
            ("Button.focus", {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})]})]})]})])
        st.configure(stil, font=("Segoe UI", 10, "bold"), padding=(18, 5), anchor="center", relief="flat",
                     borderwidth=1, background=farbe, foreground="white")
        st.map(stil, background=[("disabled", KNOPF_GESPERRT), ("pressed", gedrueckt), ("active", maus)],
               foreground=[("disabled", KNOPF_GESPERRT_TEXT)], relief=[("pressed", "sunken")])
    # Schritt 486: „Pause“ als ttk-Knopf (Gesichter, Haustiere, Duplikate suchen) - wie die Knopf-Art „pause“ (Schritt 490: gelb)
    st.layout("Pause.TButton", st.layout("Stopp.TButton"))
    st.configure("Pause.TButton", font=("Segoe UI", 10, "bold"), padding=(18, 5), anchor="center", relief="flat",
                 borderwidth=1, background=GELB_HELL, foreground=GELB_SCHRIFT)
    st.map("Pause.TButton", background=[("disabled", KNOPF_GESPERRT), ("pressed", "#f0dc8a"), ("active", "#f9edb8")],
           foreground=[("disabled", KNOPF_GESPERRT_TEXT)], relief=[("pressed", "sunken")])


# ================================================================================================================
# Schritt 151 (Umbau „Fotiqueta“, Schritt 3a): neue Oberfläche nach dem Prototyp ui_prototyp_fotiqueta.py
# (vom Nutzer am 26./27.11.2026 abgenommen): flache, helle Optik, Farben auf das Logo-Blau abgestimmt.
# ================================================================================================================
try:
    from PIL import Image, ImageDraw, ImageTk
except ImportError:                    # pragma: no cover
    Image = ImageDraw = ImageTk = None

NAME, UNTERTITEL = "Fotiqueta", _stil_text("untertitel")
SCHRIFT = "Segoe UI"
GESPERRT_GRUND = "#f3f4f6"             # gesperrte Knöpfe (alle Arten, Schritt 469) - Schrift HELLGRAU
BG = "#f3f5f9"                         # Fensterhintergrund
KARTE = "#ffffff"
RAND = "#e2e6ee"
TEXT = "#1d2433"
GRAU = "#667085"
HELLGRAU = "#98a2b3"
SEITE = "#e9edf3"                      # Seitenleiste hell (Nutzer 27.11.2026: „Nicht ganz so blau, guter Kontrast“)
SEITE_HOVER = "#dce2eb"
SEITE_AKTIV = "#1f4b8f"
SEITE_TEXT = "#1d2433"
SEITE_TITEL = "#5b6577"
SEITE_LINIE = "#d3d9e3"
AKZENT = "#2a5ea8"                     # Logo-Blau
AKZENT_DUNKEL = "#204b87"
AKZENT_HELL = "#e7eefa"
EINGABE_RAND = "#9fb6d9"                 # Rand der hellblauen Inhalts-Eingabefelder (Tag, Beschreibung)
CHIP_MARKIERT = "#cfdcf3"                # Schritt 298: markierter Tag-Chip - dezent dunkler als AKZENT_HELL
AKZENT_RGB = (42, 94, 168)
TITEL_BLAU = "#1f4b8f"                 # tiefes Blau wie Logo/aktiver Eintrag: Name im Kopf, Seitentitel
REITER_TEXT = "#3b4659"                # Unterreiter/Umschalter ohne Auswahl (dunkler als GRAU: Kontrast)
SEG_GRUND = "#dde3ee"
SEG_HOVER = "#cdd6e5"
SEG_RAND = "#c9d1df"
GRUEN, GRUEN_HELL = "#166534", "#e7f6ec"   # Schilder mit Kontrast über 4,5:1 (externe Prüfung 27.11.2026)
ROT, ROT_HELL = "#c62828", "#fde8e8"       # Farbsinn: ROT = Fehler/Gefahr/offen, WARN = Warnung/veraltet
GELB_SCHRIFT = "#6b5200"   # Schritt 404: dunkles Gelb auf GELB_HELL (Schild „!“, Kontrast über 6:1)
GELB, GELB_HELL = "#d4a106", "#fdf6d3"   # Schritt 279: Ampel (rot/gelb/grün) - gelb nur Punkt + Fläche, Schrift dunkel
WARN, WARN_HELL = GELB_SCHRIFT, GELB_HELL   # Schritt 457: Warnung/Hinweis gelb wie die Schilder (vorher Orange #b45309)
KNOPF_GRUND, KNOPF_RAND = "#f1f4f9", "#b6c0cf"      # normale Knöpfe mit Kontrast (Nutzer 27.11.2026)
KNOPF_HOVER = "#d5deeb"
KNOPF_GEDRUECKT = "#bccfee"              # Schritt 300: Rückmeldung beim Klick - tieferes Blau als beim Darüberfahren
PRIMAER_GEDRUECKT = "#5b86c6"            # … dunkle Knöpfe hellen beim Klick dagegen auf (Nutzer 11.12.2026)
KPI_GRUND = "#f7f9fc"
KPI_LAUF_GRUND, KPI_LAUF_RAND = "#d6e4fa", "#2a5ea8"      # Schritt 416: Statuswerte, die sich im Lauf ändern
KPI_FOTO_GRUND, KPI_FOTO_RAND, KPI_FOTO_MS = "#a9e3bd", "#166534", 450    # Schritt 417: kurz grün bei jedem Foto
LOG_GRUND = "#fbfcfe"
NUR_LESEN_GRUND = "#e9edf3"         # Schritt 172: schreibgeschützte Felder (nur Anzeige) grau hinterlegt
SEITENLEISTE_BREITE = 220              # Pixel bei 100 %; mal FAKTOR (Schritt 278: 205 -> 220, spanisch „Copias de
#                                        seguridad“ + Zahl-Schild passte nicht)
BILDER = {}                            # gezeichnete Häkchen/Auswahlknöpfe (müssen am Leben bleiben)
FAKTOR = 1.0                           # Bildschirmskalierung (150 % -> 1,5), für feste Breiten


def skalierung(root):
    """FAKTOR aus der Bildschirmauflösung (96 dpi = 1,0) - einmal beim Start."""
    global FAKTOR
    try:
        FAKTOR = max(1.0, root.winfo_fpixels("1i") / 96)
    except tk.TclError:
        FAKTOR = 1.0
    return FAKTOR


def px(wert):
    return int(round(wert * FAKTOR))


def zeichne_bedienbilder(groesse):
    """Moderne Häkchen und Auswahlknöpfe als Bilder (abgerundet, Logo-Blau; ausgegraut für „wirkt im Modus nicht“)."""
    if Image is None or "leer" in BILDER:
        return
    s = groesse * 4
    breit = max(4, s // 12)

    def neu():
        return Image.new("RGBA", (s, s), (0, 0, 0, 0))

    def haken(d, farbe="white"):
        d.line([(s * 0.26, s * 0.52), (s * 0.43, s * 0.69), (s * 0.75, s * 0.33)], fill=farbe,
               width=max(6, s // 9), joint="curve")
    bilder = {}
    for name, rand, fuell, mit_haken in (("leer", (152, 162, 179), (255, 255, 255), False),
                                          ("voll", AKZENT_RGB, AKZENT_RGB, True),
                                          ("aus_leer", (208, 213, 221), (246, 247, 249), False),
                                          ("aus_voll", (196, 203, 214), (196, 203, 214), True)):
        b = neu()
        d = ImageDraw.Draw(b)
        d.rounded_rectangle([4, 4, s - 5, s - 5], radius=s // 5, outline=rand + (255,), width=breit,
                            fill=fuell + (255,))
        if mit_haken:
            haken(d)
        bilder[name] = b
    for name, rand, voll in (("r_leer", (152, 162, 179), False), ("r_voll", AKZENT_RGB, True),
                             ("r_aus_leer", (208, 213, 221), False), ("r_aus_voll", (196, 203, 214), True)):
        b = neu()
        d = ImageDraw.Draw(b)
        if voll:
            d.ellipse([4, 4, s - 5, s - 5], fill=rand + (255,))
            d.ellipse([s * 0.33, s * 0.33, s * 0.67, s * 0.67], fill="white")
        else:
            d.ellipse([4, 4, s - 5, s - 5], outline=rand + (255,), width=breit, fill=(255, 255, 255, 255))
        bilder[name] = b
    for name, b in bilder.items():
        BILDER[name] = ImageTk.PhotoImage(b.resize((groesse, groesse), Image.LANCZOS))
    # Pfeil der Auswahllisten: großer Winkel mit breiter Klickfläche (Nutzer 27.11.2026: „Pfeil ist zu klein“)
    breite, hoehe = int(groesse * 1.75), groesse
    for name, farbe in (("pfeil", (59, 70, 89)), ("pfeil_aktiv", AKZENT_RGB), ("pfeil_aus", (196, 203, 214))):
        b = Image.new("RGBA", (breite * 4, hoehe * 4), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        mx, my, w = breite * 2, hoehe * 2, hoehe * 1.1
        d.line([(mx - w, my - w / 2), (mx, my + w / 2), (mx + w, my - w / 2)], fill=farbe + (255,),
               width=max(5, hoehe // 2), joint="curve")
        BILDER[name] = ImageTk.PhotoImage(b.resize((breite, hoehe), Image.LANCZOS))


EINFUEGEN_HOECHSTENS = 1000              # Zeichen je Einfügen in ein einzeiliges Feld (Ordnerpfade, Listen)
EINTRAG_HOECHSTENS = 100                 # Schritt 439: ein Tag, Ort, Album oder Name (Nutzer: „Tausend sind doch auch zu viel“)


def text_fuer_feld(text, trenner=" "):
    """Schritt 435: Text aus der Zwischenablage für ein EINZEILIGES Feld - Zeilen mit trenner verbunden, Tabs und doppelte
    Leerzeichen weg. None = zu lang (versehentlich eine ganze Webseite kopiert)."""
    text = str(text or "")
    if len(text) > 20 * EINFUEGEN_HOECHSTENS:          # nicht erst aufräumen
        return None
    if not any(z in text for z in "\r\n\t\0"):
        return text if len(text) <= EINFUEGEN_HOECHSTENS else None
    zeilen = [" ".join(z.replace("\0", "").split()) for z in text.splitlines()]
    text = trenner.join(z for z in zeilen if z)
    return text if len(text) <= EINFUEGEN_HOECHSTENS else None


def einfuegen_grenze(w, text):
    """Schritt 439: (Länge, Grenze), wenn der Text für das Feld w zu lang ist, sonst None. Hellblaue Eingabefelder nehmen
    EINEN Eintrag; Felder mit einfuege_trenner eine Liste, dort gilt die Grenze je Eintrag; die übrigen (Ordnerpfade,
    Einstellungen) nur die allgemeine Grenze."""
    if getattr(w, "einfuege_trenner", None):
        laengster = max((len(t.strip()) for t in text.split(",")), default=0)
        return (laengster, EINTRAG_HOECHSTENS) if laengster > EINTRAG_HOECHSTENS else None
    if str(w.cget("style")).startswith("Eingabe.") and len(text.strip()) > EINTRAG_HOECHSTENS:
        return len(text.strip()), EINTRAG_HOECHSTENS
    return None


def feld_einfuegen(e):
    """Schritt 435 (Nutzer 17.12.2026: „mit Copy/paste Fotiqueta zum hängen gebracht“ - eine ganze Webseite im Feld „Ort“;
    die Rückfrage danach war höher als der Bildschirm, Schritt 436): ersetzt das Einfügen aller einzeiligen Felder."""
    w = e.widget
    try:
        if w.instate(["disabled"]) or w.instate(["readonly"]):
            return "break"
        roh = w.clipboard_get()
        if getattr(w, "einfuege_trenner", None):
            roh = roh.replace(";", ",")                # Schritt 441: so trennt der Windows-Explorer („Markierungen“)
        text = text_fuer_feld(roh, getattr(w, "einfuege_trenner", " "))
        zu_lang = einfuegen_grenze(w, ",".join(roh.splitlines()) if text is None else text)
        if text is None and not zu_lang:
            zu_lang = (len(roh), EINFUEGEN_HOECHSTENS)
        if zu_lang:
            w.after_idle(lambda: gui_dialoge.messagebox.showwarning(gui_einstellungen.TITEL, _stil_text(
                "einfuegen_zu_lang", zeichen=ft_zahlen.zahl(zu_lang[0]), hoechstens=ft_zahlen.zahl(zu_lang[1])),
                parent=w.winfo_toplevel()))
            return "break"
        if w.selection_present():
            w.icursor("sel.first")
            w.delete("sel.first", "sel.last")
        w.insert("insert", text)
        w.xview("insert")
    except tk.TclError:                                # Zwischenablage leer oder ohne Text (z. B. ein Bild)
        pass
    return "break"


def richte_neuen_stil_ein(root):
    """ttk-Thema „clam“ mit den Farben der neuen Oberfläche. Häkchen und Auswahlknöpfe ALLER ttk-Elemente bekommen
    die gezeichneten Bilder - so sehen auch die übernommenen Inhalte der alten Reiter gleich modern aus."""
    skalierung(root)
    for klasse in ("TEntry", "TCombobox", "TSpinbox"):       # Schritt 435
        root.bind_class(klasse, "<<Paste>>", feld_einfuegen)
    zeichne_bedienbilder(px(16))
    st = ttk.Style()
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure(".", font=(SCHRIFT, 9), background=KARTE, foreground=TEXT)
    for stil in ("TFrame", "TLabel", "TLabelframe", "TCheckbutton", "TRadiobutton"):
        st.configure(stil, background=KARTE, foreground=TEXT)
    # ausgegraut (wirkt im gewählten Modus nicht): nur die Schrift grau - der Hintergrund bleibt weiß (Nutzer
    # 27.11.2026: „Warum hat der ausgegraute Text so einen grauen Hintergrund?“ - clam färbt ihn sonst grau)
    for stil in ("TLabel", "TCheckbutton", "TRadiobutton"):
        st.map(stil, background=[("disabled", KARTE), ("active", KARTE)], foreground=[("disabled", HELLGRAU)])
    if "leer" in BILDER:
        for art, praefix in (("Checkbutton", ""), ("Radiobutton", "r_")):
            name = f"Fq.{art}.indicator"
            try:
                st.element_create(name, "image", BILDER[praefix + "leer"],
                                  ("disabled", "selected", BILDER[praefix + "aus_voll"]),
                                  ("disabled", BILDER[praefix + "aus_leer"]),
                                  ("selected", BILDER[praefix + "voll"]), sticky="w", width=px(16) + px(8))
            except tk.TclError:                    # schon vorhanden (zweites Fenster im selben Programm)
                pass
            st.layout(f"T{art}", [(f"{art}.padding", {"sticky": "nswe", "children": [
                (name, {"side": "left", "sticky": ""}),
                (f"{art}.focus", {"side": "left", "sticky": "w", "children": [
                    (f"{art}.label", {"sticky": "nswe"})]})]})])
    st.configure("TEntry", fieldbackground="white", bordercolor=RAND, lightcolor=RAND, darkcolor=RAND, padding=(5, 3))
    # Schritt 172 (Nutzer 28.11.2026: „dann muss er grau hinterlegt sein, damit niemand auf die Idee kommt, hier was
    # reinschreiben zu wollen“): schreibgeschützte Felder grau, ohne blauen Fokusrahmen; Text bleibt gut lesbar
    st.map("TEntry", bordercolor=[("readonly", RAND), ("focus", AKZENT)],
           lightcolor=[("readonly", RAND), ("focus", AKZENT)],
           fieldbackground=[("disabled", "#f6f7f9"), ("readonly", NUR_LESEN_GRUND)], foreground=[("disabled", HELLGRAU)])
    st.configure("TCombobox", fieldbackground="white", bordercolor=RAND, lightcolor=RAND, darkcolor=RAND,
                 padding=(5, 3), arrowsize=px(13))
    # lightcolor/darkcolor mit: sonst blieb der rechte Rand bei Fokus hellgrau (Nutzer 30.11.2026: „wird der blaue Rand
    # … rechts abgeschnitten?“)
    st.map("TCombobox", bordercolor=[("focus", AKZENT), ("active", AKZENT)],
           lightcolor=[("focus", AKZENT), ("active", AKZENT)], darkcolor=[("focus", AKZENT), ("active", AKZENT)],
           fieldbackground=[("readonly", "white")],
           # nach der Auswahl blieb der Name grau markiert (Nutzer 27.11.2026, Screenshot): ohne Fokus keine Markierung
           selectbackground=[("!focus", "white"), ("focus", AKZENT_HELL)],
           selectforeground=[("!focus", TEXT), ("focus", TEXT)])
    # Nutzer 11.12.2026 („bei ‚Tag‘ geht es komplett unter, hier etwas eingeben zu können“): Eingabefelder für Inhalte
    # (Tag, Beschreibung) hellblau mit blauem Rand - wie die Beschreibung im Tag-Editor
    st.configure("Eingabe.TEntry", fieldbackground=AKZENT_HELL, bordercolor=EINGABE_RAND, lightcolor=EINGABE_RAND,
                 darkcolor=EINGABE_RAND)
    st.map("Eingabe.TEntry", bordercolor=[("focus", AKZENT), ("hover", AKZENT)],
           lightcolor=[("focus", AKZENT), ("hover", AKZENT)], darkcolor=[("focus", AKZENT), ("hover", AKZENT)])
    st.configure("Eingabe.TCombobox", fieldbackground=AKZENT_HELL, bordercolor=EINGABE_RAND, lightcolor=EINGABE_RAND,
                 darkcolor=EINGABE_RAND)
    st.map("Eingabe.TCombobox", bordercolor=[("focus", AKZENT), ("active", AKZENT)],
           lightcolor=[("focus", AKZENT), ("active", AKZENT)], darkcolor=[("focus", AKZENT), ("active", AKZENT)],
           selectbackground=[("!focus", AKZENT_HELL), ("focus", "#c3d3ee")],
           selectforeground=[("!focus", TEXT), ("focus", TEXT)])
    # Schritt 250: wichtige Auswahl (Sprache der Tags) - Wert dunkelblau wie Abschnittsüberschriften, gesperrt grau
    st.configure("Wert.TCombobox", foreground=AKZENT_DUNKEL)
    st.map("Wert.TCombobox", foreground=[("disabled", GRAU)],
           fieldbackground=[("disabled", BG), ("readonly", "white")],
           selectforeground=[("disabled", GRAU), ("!focus", AKZENT_DUNKEL), ("focus", AKZENT_DUNKEL)],
           selectbackground=[("disabled", BG), ("!focus", "white"), ("focus", AKZENT_HELL)])
    if "pfeil" in BILDER:
        try:
            st.element_create("Fq.Combobox.downarrow", "image", BILDER["pfeil"],
                              ("disabled", BILDER["pfeil_aus"]), ("active", BILDER["pfeil_aktiv"]),
                              ("pressed", BILDER["pfeil_aktiv"]), sticky="", padding=(px(6), 0))
        except tk.TclError:                        # schon vorhanden (zweites Fenster im selben Programm)
            pass
        # Pfeil INNERHALB des Feldrahmens (vorher eigener kleiner Kasten daneben)
        st.layout("TCombobox", [("Combobox.field", {"sticky": "nswe", "children": [
            ("Fq.Combobox.downarrow", {"side": "right", "sticky": "ns"}),
            ("Combobox.padding", {"expand": "1", "sticky": "nswe", "children": [
                ("Combobox.textarea", {"sticky": "nswe"})]})]})])
    st.configure("TButton", background=KNOPF_GRUND, bordercolor=KNOPF_RAND, lightcolor=KNOPF_GRUND,
                 darkcolor=KNOPF_GRUND, foreground=TEXT, padding=(10, 4), relief="solid", borderwidth=1)
    # Schritt 300 (Nutzer 11.12.2026): blauer Rand nur beim Darüberfahren - nach dem Klick blieb er stehen (Fokus);
    # beim Klick als Rückmeldung ein tieferes Blau (gedrückt steht vor „active“, sonst gewinnt das Darüberfahren)
    st.map("TButton", background=[("disabled", GESPERRT_GRUND), ("pressed", KNOPF_GEDRUECKT), ("active", KNOPF_HOVER)],
           bordercolor=[("pressed", AKZENT_DUNKEL), ("active", AKZENT)],
           foreground=[("disabled", HELLGRAU), ("pressed", AKZENT_DUNKEL), ("active", AKZENT_DUNKEL)],
           lightcolor=[("pressed", KNOPF_GEDRUECKT), ("active", KNOPF_HOVER)],
           darkcolor=[("pressed", KNOPF_GEDRUECKT), ("active", KNOPF_HOVER)])
    # Hauptknopf (blau) und Gefahren-Knopf (rote Schrift) für ttk-Knöpfe, die gesperrt werden können (state) - 3c, Prototyp
    st.configure("Primaer.TButton", background=AKZENT, foreground="white", bordercolor=AKZENT, lightcolor=AKZENT,
                 darkcolor=AKZENT, font=(SCHRIFT, 9, "bold"))
    # Schritt 469 (Nutzer 19.12.2026: „der Button bleibt im Lauf blau - sollte ausgegraut sein“): gesperrt grau wie
    # jeder gesperrte Knopf (Regel 9), nicht hellblau
    st.map("Primaer.TButton", background=[("disabled", GESPERRT_GRUND), ("pressed", PRIMAER_GEDRUECKT),
                                          ("active", AKZENT_DUNKEL)],
           foreground=[("disabled", HELLGRAU), ("active", "white")],
           bordercolor=[("disabled", KNOPF_RAND), ("pressed", PRIMAER_GEDRUECKT), ("active", AKZENT_DUNKEL)],
           lightcolor=[("disabled", GESPERRT_GRUND), ("pressed", PRIMAER_GEDRUECKT), ("active", AKZENT_DUNKEL)],
           darkcolor=[("disabled", GESPERRT_GRUND), ("pressed", PRIMAER_GEDRUECKT), ("active", AKZENT_DUNKEL)])
    st.configure("Gefahr.TButton", foreground=ROT)
    st.map("Gefahr.TButton", foreground=[("disabled", HELLGRAU), ("active", ROT)],
           background=[("disabled", "#f3f4f6"), ("pressed", ROT_HELL), ("active", KNOPF_HOVER)],
           bordercolor=[("pressed", ROT), ("active", ROT)])
    # beschriftete Rahmen der übernommenen Reiterinhalte: EINE weiße Karte (Rand unsichtbar, sonst stand die
    # Überschrift über einer zweiten Umrandung), Überschrift innen links, dunkel und fett
    st.configure("Gruppe.TLabelframe", background=KARTE, bordercolor=KARTE, lightcolor=KARTE, darkcolor=KARTE,
                 relief="flat", borderwidth=0, padding=(px(14), px(1), px(14), px(8)),
                 labelmargins=(px(14), px(8), px(14), px(3)))         # enger: „ohne scrollen“ (Nutzer 27.11.2026)
    # Rahmentitel im dunkleren Akzent-Blau (Nutzer 27.11.2026), Seitentitel und Name im tiefen Blau (TITEL_BLAU)
    st.configure("Gruppe.TLabelframe.Label", background=KARTE, foreground=AKZENT_DUNKEL, font=(SCHRIFT, 10, "bold"))
    # Schritt 495: Karte für Gefährliches („Alle Einstellungen zurücksetzen“) - ganz hellrot mit roter Überschrift
    st.configure("Gefahr.Gruppe.TLabelframe", background=ROT_HELL, bordercolor=ROT_HELL, lightcolor=ROT_HELL,
                 darkcolor=ROT_HELL, relief="flat", borderwidth=0, padding=(px(14), px(1), px(14), px(8)),
                 labelmargins=(px(14), px(8), px(14), px(3)))
    st.configure("Gefahr.Gruppe.TLabelframe.Label", background=ROT_HELL, foreground=ROT, font=(SCHRIFT, 10, "bold"))
    # Schritt 331 (Nutzer 13.12.2026: der aktive Filter „entspricht nicht unserem Design“): Filter-Leisten (Lauf-Übersicht,
    # Problemfotos, Nacharbeiten) wie der Modus-Umschalter auf „Fotos taggen“ - gewählt blau mit weißer, fetter Schrift,
    # sonst hellgrau, beim Darüberfahren etwas dunkler; in segment_leiste() mit Rand. Vorher je Fenster anders (grau)
    for k in ("background", "lightcolor", "darkcolor", "bordercolor", "focuscolor"):
        st.configure("Filter.Toolbutton", **{k: SEG_GRUND})
    st.configure("Filter.Toolbutton", foreground=REITER_TEXT, padding=(px(12), px(5)), relief="flat", borderwidth=0,
                 font=(SCHRIFT, 9))
    st.map("Filter.Toolbutton",
           # Schritt 419: „disabled“ zuerst - gesperrt darf auch die gewählte Seite nicht mehr blau sein
           background=[("disabled", SEG_GRUND), ("selected", AKZENT), ("active", SEG_HOVER)],
           lightcolor=[("disabled", SEG_GRUND), ("selected", AKZENT), ("active", SEG_HOVER)],
           darkcolor=[("disabled", SEG_GRUND), ("selected", AKZENT), ("active", SEG_HOVER)],
           bordercolor=[("disabled", SEG_GRUND), ("selected", AKZENT), ("active", SEG_HOVER)],
           foreground=[("disabled", HELLGRAU), ("selected", "white")],
           font=[("selected", (SCHRIFT, 9, "bold"))])
    st.configure("Flach.Filter.Toolbutton", padding=(px(12), px(3)), anchor="center")      # Schritt 419: in einer Zeile mit Eingabefeldern
    _regler_stil(st)
    # dünner Balken ohne Rahmen (Nutzer 27.11.2026: „fetter grauer Balken“) - eigene Anordnung, damit „thickness“ wirkt
    st.layout("Fort.Horizontal.TProgressbar", [("Horizontal.Progressbar.trough", {"sticky": "nswe", "children": [
        ("Horizontal.Progressbar.pbar", {"side": "left", "sticky": "ns"})]})])
    st.configure("Fort.Horizontal.TProgressbar", troughcolor="#e6eaf2", background="#16a34a", bordercolor="#e6eaf2",
                 lightcolor="#16a34a", darkcolor="#16a34a", thickness=px(5), borderwidth=0)
    st.configure("Horizontal.TProgressbar", troughcolor="#e6eaf2", background="#16a34a", bordercolor="#e6eaf2",
                 lightcolor="#16a34a", darkcolor="#16a34a")
    # gut sichtbarer Bildlauf ohne Pfeile (Nutzer 27.11.2026: „Kein Bildlauf rechts sichtbar“)
    st.layout("Duenn.Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
        ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    st.configure("Duenn.Vertical.TScrollbar", troughcolor="#e4e8f0", background="#9aa5b8", bordercolor="#e4e8f0",
                 lightcolor="#9aa5b8", darkcolor="#9aa5b8", arrowsize=px(11), width=px(11), gripcount=0)
    st.map("Duenn.Vertical.TScrollbar", background=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)],
           lightcolor=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)],
           darkcolor=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)])
    # Schritt 278: waagrecht im selben Stil (Ordnerbaum in „Nacharbeiten“, lange Dateinamen und Gründe)
    st.layout("Duenn.Horizontal.TScrollbar", [("Horizontal.Scrollbar.trough", {"sticky": "we", "children": [
        ("Horizontal.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    st.configure("Duenn.Horizontal.TScrollbar", troughcolor="#e4e8f0", background="#9aa5b8", bordercolor="#e4e8f0",
                 lightcolor="#9aa5b8", darkcolor="#9aa5b8", arrowsize=px(11), width=px(11), gripcount=0)
    st.map("Duenn.Horizontal.TScrollbar", background=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)],
           lightcolor=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)],
           darkcolor=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)])
    # Nutzer 27.11.2026 („Scrollbalken?“): ALLE senkrechten Rollbalken im neuen Stil - auch die, die keinen Stil angeben
    st.layout("Vertical.TScrollbar", st.layout("Duenn.Vertical.TScrollbar"))
    st.configure("Vertical.TScrollbar", troughcolor="#e4e8f0", background="#9aa5b8", bordercolor="#e4e8f0",
                 lightcolor="#9aa5b8", darkcolor="#9aa5b8", arrowsize=px(11), width=px(11), gripcount=0)
    st.map("Vertical.TScrollbar", background=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)],
           lightcolor=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)],
           darkcolor=[("active", AKZENT), ("pressed", AKZENT_DUNKEL)])
    st.configure("Treeview", rowheight=px(24), fieldbackground="white", bordercolor=RAND)
    st.configure("Treeview.Heading", font=(SCHRIFT, 9, "bold"), background="#f5f7fb", foreground=GRAU,
                 bordercolor=RAND, relief="flat")
    st.map("Treeview", background=[("selected", AKZENT_HELL)], foreground=[("selected", TEXT)])
    root.configure(bg=BG)


def _regler_stil(st):
    """Moderne Schieberegler (Nutzer 27.11.2026: „Schieberegler sind nicht modern“): dünne helle Schiene, runder Knopf
    in Logo-Blau mit weißem Rand, beim Darüberfahren/Ziehen dunkler - gezeichnet wie die Häkchen."""
    if Image is None or "regler_knopf" in BILDER:
        return
    g = px(18)
    s = g * 4

    def knopf(farbe):
        b = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        d.ellipse([2, 2, s - 3, s - 3], fill=(255, 255, 255, 255))
        d.ellipse([s * 0.12, s * 0.12, s * 0.88, s * 0.88], fill=farbe + (255,))
        return ImageTk.PhotoImage(b.resize((g, g), Image.LANCZOS))
    BILDER["regler_knopf"] = knopf(AKZENT_RGB)
    BILDER["regler_knopf_aktiv"] = knopf((32, 75, 135))
    BILDER["regler_knopf_aus"] = knopf((196, 203, 214))
    breite = px(40)
    schiene = Image.new("RGBA", (breite * 4, s), (0, 0, 0, 0))
    hoehe = max(8, s // 5)
    ImageDraw.Draw(schiene).rounded_rectangle([0, (s - hoehe) // 2, breite * 4 - 1, (s + hoehe) // 2],
                                              radius=hoehe // 2, fill=(214, 220, 230, 255))
    BILDER["regler_schiene"] = ImageTk.PhotoImage(schiene.resize((breite, g), Image.LANCZOS))
    rand = px(5)
    try:
        st.element_create("Fq.Horizontal.Scale.trough", "image", BILDER["regler_schiene"],
                          border=(rand, 0, rand, 0), sticky="ew")
        st.element_create("Fq.Horizontal.Scale.slider", "image", BILDER["regler_knopf"],
                          ("disabled", BILDER["regler_knopf_aus"]), ("pressed", BILDER["regler_knopf_aktiv"]),
                          ("active", BILDER["regler_knopf_aktiv"]))
    except tk.TclError:                        # schon vorhanden (zweites Fenster im selben Programm)
        pass
    st.layout("Fq.Horizontal.TScale", [("Fq.Horizontal.Scale.trough", {"sticky": "nswe", "children": [
        ("Fq.Horizontal.Scale.slider", {"side": "left", "sticky": ""})]})])
    st.configure("Fq.Horizontal.TScale", background=KARTE)


def teiler_mitlaufend(teiler, anteil, links_min, rechts_min):
    """Schritt 279 (Nutzer 07.12.2026, „Problemfotos“ kleiner gezogen: Liste nur noch ein Streifen): beim Ändern der
    Fenstergröße behält die linke Seite ihren ANTEIL (statt fester Trennerposition), nie schmaler als links_min, rechts
    nie schmaler als rechts_min (Pixel bei 100 %). Zieht man den Trenner von Hand, gilt danach dieses Verhältnis."""
    zustand = {"anteil": anteil}

    def setzen(_e=None):
        try:
            breite = teiler.winfo_width()
            if breite < 50:
                return
            links = max(px(links_min), min(int(breite * zustand["anteil"]), breite - px(rechts_min)))
            if abs(teiler.sashpos(0) - links) > 1:
                teiler.sashpos(0, links)
        except tk.TclError:
            pass

    def gezogen(_e=None):
        try:
            breite = teiler.winfo_width()
            if breite >= 50:
                zustand["anteil"] = teiler.sashpos(0) / breite
        except tk.TclError:
            pass
    teiler.bind("<Configure>", setzen, add="+")
    teiler.bind("<ButtonRelease-1>", gezogen, add="+")
    teiler.after(50, setzen)
    zustand["setzen"] = setzen
    return zustand


def rollbalken_bei_bedarf(balken, vor=None):
    """yscrollcommand für Listen/Textfelder: der Rollbalken erscheint nur, wenn der Inhalt nicht ganz hineinpasst
    (Nutzer 27.11.2026: Rollbalken bei einer einzigen Zeile). Mit grid gesetzt; ist der Balken mit pack
    gesetzt, ist vor das Element daneben (Liste) - Schritt 399: sonst blieb er in „Ordner-Angaben“ immer stehen."""
    def setzen(erst, letzt):
        balken.set(erst, letzt)
        try:
            alles = float(erst) <= 0.0 and float(letzt) >= 1.0
            if vor is not None:
                if alles:
                    balken.pack_forget()
                elif not balken.winfo_manager():
                    balken.pack(side="right", fill="y", before=vor)
            elif alles:
                balken.grid_remove()
            else:
                balken.grid()
        except tk.TclError:
            pass
    return setzen


ORDNER_PUNKT_FARBEN = {"gruen": (22, 101, 52), "gelb": (212, 161, 6), "offen": (110, 120, 136)}


def ordner_symbol(groesse=None, punkt=None):
    """Kleines Ordnersymbol in Logo-Blau für Ordnerbäume (Nutzer 27.11.2026: „Die Ordner sind auch sehr blass“).
    Schritt 352: punkt = "gruen"/"gelb"/"offen" setzt rechts neben den Ordner einen farbigen Punkt (Ordner-Angaben:
    stehen in allen Fotos / fehlen noch / nicht geprüft), punkt = "leer" gibt dasselbe breite Bild ohne Punkt (damit
    die Namen im Baum bündig bleiben)."""
    groesse = groesse or px(16)
    schluessel = f"ordner_{groesse}" + (f"_{punkt}" if punkt else "")
    if schluessel in BILDER or Image is None:
        return BILDER.get(schluessel)
    s = groesse * 4
    luft = int(s * (0.95 if punkt else 0.45))   # rechts etwas Abstand zum Namen (Symbol klebte sonst am Text)
    b = Image.new("RGBA", (s + luft, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([s * 0.06, s * 0.18, s * 0.46, s * 0.36], radius=s // 14, fill=(32, 75, 135, 255))  # Lasche
    d.rounded_rectangle([s * 0.06, s * 0.28, s * 0.94, s * 0.84], radius=s // 10, fill=AKZENT_RGB + (255,))
    d.rounded_rectangle([s * 0.06, s * 0.40, s * 0.94, s * 0.84], radius=s // 10, fill=(84, 133, 201, 255))
    if punkt in ORDNER_PUNKT_FARBEN:
        mx, my, r = s * 1.36, s * 0.56, s * 0.2
        d.ellipse([mx - r, my - r, mx + r, my + r], fill=ORDNER_PUNKT_FARBEN[punkt] + (255,))
    BILDER[schluessel] = ImageTk.PhotoImage(b.resize(((s + luft) // 4, groesse), Image.LANCZOS))
    return BILDER[schluessel]


# Schritt 468 (Nutzer 19.12.2026: „ein paar Icons, die die Funktion darstellen, wären auch nicht verkehrt“): schlichte
# Linien-Symbole für den Assistenten „Ordner bereinigen“ - gezeichnet wie ordner_symbol (nie Emoji, Regel 9).
# Koordinaten in einem 24er-Raster: ("l", Punkte…) Linienzug, ("r", x0, y0, x1, y1) Rechteck, ("k", x, y, r) Kreis
LINIEN_SYMBOLE = {
    "duplikate": [("r", 8, 8, 20, 20), ("l", 16, 8, 16, 5, 4, 5, 4, 16, 8, 16)],
    "namen": [("l", 4, 20, 8, 20, 19, 9, 15, 5, 4, 16, 4, 20), ("l", 13, 7, 17, 11)],
    "ordner": [("l", 3, 7, 3, 19, 21, 19, 21, 8, 11, 8, 9, 5, 3, 5, 3, 7)],
    "liste": [("l", 9, 6, 20, 6), ("l", 9, 12, 20, 12), ("l", 9, 18, 20, 18), ("k", 4.5, 6, 1), ("k", 4.5, 12, 1),
              ("k", 4.5, 18, 1)],
    "abschluss": [("l", 5, 21, 5, 4), ("l", 5, 4, 17, 4, 14, 8, 17, 12, 5, 12)],
    "video": [("r", 3, 6, 16, 18), ("l", 16, 10, 21, 7, 21, 17, 16, 14)],
    "plan": [("r", 5, 5, 19, 21), ("r", 9, 3, 15, 7), ("l", 9, 12, 15, 12), ("l", 9, 16, 13, 16)],
    "oeffnen": [("l", 14, 4, 20, 4, 20, 10), ("l", 20, 4, 11, 13), ("l", 18, 14, 18, 20, 4, 20, 4, 6, 10, 6)],
    "neu": [("b", 4, 4, 20, 20, 30, 300), ("l", 20, 5, 20, 11, 14, 11)],
    "rueckgaengig": [("l", 9, 14, 4, 9, 9, 4), ("l", 4, 9, 15, 9), ("b", 10, 9, 20, 19, 270, 90), ("l", 15, 19, 12, 19)],
    "papierkorb": [("l", 4, 7, 20, 7), ("l", 6, 7, 7, 20, 17, 20, 18, 7), ("l", 9, 7, 9, 4, 15, 4, 15, 7),
                   ("l", 10, 11, 10, 17), ("l", 14, 11, 14, 17)],
    "hinweis": [("k", 12, 12, 9), ("l", 12, 11, 12, 16), ("k", 12, 8, 0.6)],
    "optionen": [("l", 4, 6, 14, 6), ("l", 18, 6, 20, 6), ("k", 16, 6, 2), ("l", 4, 12, 8, 12), ("l", 12, 12, 20, 12),
                 ("k", 10, 12, 2), ("l", 4, 18, 16, 18), ("k", 18, 18, 2)],
}


def linien_symbol(art, groesse=None, farbe=None):
    """Schritt 468: Linien-Symbol aus LINIEN_SYMBOLE als Bild (für Knöpfe mit compound="left" und Überschriften);
    None ohne Pillow. farbe als (r, g, b), Vorgabe Logo-Blau."""
    groesse = groesse or px(16)
    farbe = tuple(farbe or AKZENT_RGB)
    schluessel = f"linie_{art}_{groesse}_{farbe}"
    if schluessel in BILDER or Image is None or art not in LINIEN_SYMBOLE:
        return BILDER.get(schluessel)
    s = groesse * 4
    f = s / 24.0
    b = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    w = max(2, int(round(2 * f)))
    for teil in LINIEN_SYMBOLE[art]:
        z = [v * f for v in teil[1:]]
        if teil[0] == "l":
            d.line(z, fill=farbe + (255,), width=w, joint="curve")
            for x, y in (z[0:2], z[-2:]):
                d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=farbe + (255,))
        elif teil[0] == "r":
            d.rounded_rectangle(z, radius=2 * f, outline=farbe + (255,), width=w)
        elif teil[0] == "k":
            x, y, r = z
            if r <= 1.2 * f:
                d.ellipse([x - w * 0.6, y - w * 0.6, x + w * 0.6, y + w * 0.6], fill=farbe + (255,))
            else:
                d.ellipse([x - r, y - r, x + r, y + r], outline=farbe + (255,), width=w)
        elif teil[0] == "b":
            d.arc(z[:4], teil[5], teil[6], fill=farbe + (255,), width=w)
    BILDER[schluessel] = ImageTk.PhotoImage(b.resize((groesse, groesse), Image.LANCZOS))
    return BILDER[schluessel]


def pause_symbol(farbe=None, groesse=None):
    """Schritt 490 (Nutzer 19.12.2026: „❚❚“ zu weit auseinander, „⏸“ zeichnet Windows als enges Kästchen - „die Grafik
    wäre super, nur jetzt zu eng“): Pause-Symbol selbst gezeichnet - zwei abgerundete Balken mit deutlichem Abstand, rechts
    etwas Luft zum Text. farbe als „#rrggbb“ (Standard: dunkles Gelb wie der Pause-Knopf)."""
    farbe = farbe or GELB_SCHRIFT
    groesse = groesse or px(12)
    schluessel = f"pause_{farbe}_{groesse}"
    if schluessel in BILDER or Image is None:
        return BILDER.get(schluessel)
    s = groesse * 4
    breit = int(s * 1.25)                                   # Balken auf 1 s, dahinter Luft zum Text
    rgb = tuple(int(farbe[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    b = Image.new("RGBA", (breit, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    for x0 in (0.06, 0.64):                                 # Balken 0.28 breit, Abstand 0.30 (Nutzer: „zu eng“)
        d.rounded_rectangle([s * x0, s * 0.08, s * (x0 + 0.28), s * 0.92], radius=s // 16, fill=rgb)
    BILDER[schluessel] = ImageTk.PhotoImage(b.resize((breit // 4, groesse), Image.LANCZOS))
    return BILDER[schluessel]


def leer_bild():
    """Schritt 491: durchsichtiges 1×1-Bild - mit einem Bild rechnet ein tk-Label die Breite in Punkten statt in Zeichen,
    so bleiben Knöpfe mit und ohne Pause-Symbol auf den Punkt gleich breit."""
    if "_leer_1px" not in BILDER:
        try:
            BILDER["_leer_1px"] = tk.PhotoImage(width=1, height=1)
        except tk.TclError:
            return None
    return BILDER["_leer_1px"]


def knopf_fest(knopf, text, texte, bild=None, groesse=None):
    """Schritt 491 (Nutzer 19.12.2026: „Der Button ‚Pause / Start / Fortsetzen‘ sollte immer die maximal benötigte Breite
    haben … sonst hüpft die Stoppen-Taste nach links und rechts“): text zeigen (bild = Pause-Symbol oder None), Breite
    so groß wie der längste der texte samt Pause-Symbol."""
    try:
        schrift = tkfont.Font(root=knopf, font=knopf.cget("font"))
        p = pause_symbol(None, groesse)                    # gleich groß wie das Symbol im Knopf
        breite = max(schrift.measure(t) for t in texte) + (p.width() if p else 0) + 2
        if not int(str(knopf.cget("highlightthickness"))):      # Rand wie „Pause“, unsichtbar in der Farbe dahinter
            knopf.configure(highlightthickness=1, highlightbackground=knopf.master.cget("bg"))
        knopf.configure(text=text, image=bild or leer_bild() or "", compound="left", width=breite)
    except tk.TclError:
        pass


def ordner_symbol_stand(pfad):
    """Schritt 352/355: Ordnersymbol für die Ordnerbäume von Tag-Editor und „Ordner-Angaben“ - Ordner mit eigenen
    Ordner-Angaben mit Punkt in Ampelfarbe (grün: stehen in allen Fotos, gelb: fehlen noch, grau: nicht geprüft)."""
    if not os.path.isfile(os.path.join(pfad, ft_ordnerangaben.ORDNER_ANGABEN_DATEI)):
        return ordner_symbol(punkt="leer")
    stand = ft_ordnerangaben.ordner_angaben_stand(pfad)
    if ft_ordnerangaben.ordner_angaben_offen(pfad):             # Schritt 402: noch in die Fotos zu schreiben
        return ordner_symbol(punkt="gelb")
    return ordner_symbol(punkt="offen" if stand is None else ("gruen" if stand else "gelb"))


def ordner_punkte_legende(eltern, grund=None):
    """Schritt 356 (Nutzer 13.12.2026; gelb „eher ‚nicht im Foto gespeichert‘“): kleine Erklärung der Punkte unter den
    Ordnerbäumen von Tag-Editor und „Ordner-Angaben“ - Punkt in Ampelfarbe, daneben grau, was er bedeutet."""
    grund = grund or KARTE
    f = tk.Frame(eltern, bg=grund)
    tk.Label(f, text=_stil_text("ordner_punkte", "titel"), font=(SCHRIFT, 8), fg=GRAU, bg=grund, anchor="w").grid(
        row=0, column=0, columnspan=2, sticky="w")
    for z, schl in enumerate(("gruen", "gelb", "offen"), start=1):
        tk.Label(f, text="●", font=(SCHRIFT, 9), fg="#%02x%02x%02x" % ORDNER_PUNKT_FARBEN[schl], bg=grund).grid(
            row=z, column=0, sticky="nw", padx=(px(4), px(4)))
        tk.Label(f, text=_stil_text("ordner_punkte", schl), font=(SCHRIFT, 8), fg=GRAU, bg=grund, anchor="w",
                 justify="left", wraplength=px(240)).grid(row=z, column=1, sticky="w")
    return f


def segment_breite_fest(knoepfe):
    """Schritt 422 (Nutzer-Bild 16.12.2026: „nach der K“): der gewählte Knopf ist fett und damit breiter, ttk behält aber die
    Breite von vorher - der Text war abgeschnitten. Jeder Knopf bekommt gleich die Breite für die fette Schrift."""
    fett = tkfont.Font(font=(SCHRIFT, 9, "bold"))
    null = max(1, tkfont.Font(font=(SCHRIFT, 9)).measure("0"))
    for k in knoepfe:
        k.configure(width=-(-fett.measure(str(k.cget("text"))) // null))


def segment_leiste(eltern):
    """Schritt 331: Rahmen für eine Filter-Leiste (ttk.Radiobutton mit style="Filter.Toolbutton", je pack(side="left",
    padx=2, pady=2)) - hellgrau mit feinem Rand wie der Modus-Umschalter auf „Fotos taggen“."""
    return tk.Frame(eltern, bg=SEG_GRUND, highlightthickness=1, highlightbackground=SEG_RAND)


def fenster_kopf(fenster, titel, logo_pfad=None):
    """Kopf der Fenster (Tag-Editor, Gesichter zuordnen, Problemfotos) wie im Hauptfenster: Logo + Fensternamen in tiefem
    Blau, darunter klein „Fotiqueta“ (Nutzer 27.11.2026). Gibt (Kopf-Rahmen, Bereich für Pfad/Infos, Bereich rechts)
    zurück; das Logo-Bild hängt am Kopf-Rahmen (sonst räumt Python es weg)."""
    kopf = tk.Frame(fenster, bg=KARTE, highlightthickness=1, highlightbackground=RAND)
    kopf.pack(fill="x")
    marke = tk.Frame(kopf, bg=KARTE)
    marke.pack(side="left", padx=(px(14), px(16)), pady=px(8))
    kopf.logo = lade_logo(logo_pfad, px(40))
    if kopf.logo:
        tk.Label(marke, image=kopf.logo, bg=KARTE).pack(side="left")
    txt = tk.Frame(marke, bg=KARTE)
    txt.pack(side="left", padx=(px(8), 0))
    tk.Label(txt, text=titel, font=(SCHRIFT, 15, "bold"), fg=TITEL_BLAU, bg=KARTE).pack(anchor="w")
    tk.Label(txt, text=NAME, font=(SCHRIFT, 8), fg=GRAU, bg=KARTE).pack(anchor="w")
    rechts = tk.Frame(kopf, bg=KARTE)
    rechts.pack(side="right", padx=px(14), pady=px(8))
    mitte = tk.Frame(kopf, bg=KARTE)
    mitte.pack(side="left", fill="x", expand=True, pady=px(8))
    return kopf, mitte, rechts


def karten_stil(fenster):
    """Fenster mit drei Bereichen als weiße Karten auf hellem Grund: Grund + dezente Trenner, Bäume kräftiger."""
    fenster.configure(bg=BG)
    st = ttk.Style(fenster)
    st.configure("TPanedwindow", background=BG)
    st.configure("Sash", sashthickness=px(10), gripcount=0, background=BG, bordercolor=BG, lightcolor=BG, darkcolor=BG)
    # Ordnerbäume: dunkle, etwas größere Schrift, Auswahl hellblau mit blauer Schrift
    zeile = tkfont.Font(fenster, family=SCHRIFT, size=10).metrics("linespace") + px(10)
    st.configure("Ordner.Treeview", font=(SCHRIFT, 10), foreground=TEXT, rowheight=zeile, fieldbackground=KARTE,
                 background=KARTE, bordercolor=KARTE, lightcolor=KARTE, darkcolor=KARTE)
    st.map("Ordner.Treeview", background=[("selected", AKZENT_HELL)], foreground=[("selected", AKZENT_DUNKEL)])


def karte_bereich(eltern):
    """Weiße Karte als Bereich eines PanedWindow."""
    return tk.Frame(eltern, bg=KARTE, highlightthickness=1, highlightbackground=RAND, highlightcolor=RAND, padx=px(10),
                    pady=px(8))


def regler(eltern, var, von=-2, bis=2, laenge=140, hinweis=None):
    """Moderner Regler mit ganzen Stufen (von … bis) an einer IntVar - rastet beim Loslassen auf die nächste Stufe
    ein; Änderungen der Variable (z. B. „Standardwerte“) bewegen den Knopf mit."""
    s = ttk.Scale(eltern, from_=von, to=bis, orient="horizontal", length=px(laenge), style="Fq.Horizontal.TScale")
    s.set(var.get())

    def bewegt(wert):
        stufe = int(round(float(wert)))
        if var.get() != stufe:
            var.set(stufe)
    s.configure(command=bewegt)
    s.bind("<ButtonRelease-1>", lambda e: s.set(var.get()), add="+")
    var.trace_add("write", lambda *_: abs(float(s.get()) - var.get()) > 0.5 and s.set(var.get()))
    if hinweis:
        gui_dialoge.Hinweis(s, hinweis)
    return s


class Knopf(tk.Label):
    """Flacher Knopf: art = primaer | sekundaer | gefahr | leise | erfolg. Mit Tastatur bedienbar (Tab, Leertaste,
    Enter) - im Prototyp noch nicht (externe Prüfung 27.11.2026, Vormerkung „Knöpfe per Tastatur bedienbar“).
    invoke() wie bei ttk.Button (auch für Tests)."""
    STILE = {"primaer": (AKZENT, "white", AKZENT_DUNKEL), "sekundaer": (KNOPF_GRUND, TEXT, KNOPF_HOVER),
             "gefahr": ("#ffffff", ROT, ROT_HELL), "leise": (BG, AKZENT, "#e9edf5"),
             "erfolg": (GRUEN, "white", "#116432"), "stopp": (ROT, "white", "#a51f1f"),
             # Schritt 485 hellblau („B“); Schritt 490 (Nutzer 19.12.2026: „eigentlich zurück zu A mit unseren Farben“):
             # Infogelb wie das Schild „!“ - gelbe Fläche, dunkelgelbe Schrift, gelber Rand
             "pause": (GELB_HELL, GELB_SCHRIFT, "#f9edb8")}
    RAND = {"sekundaer": KNOPF_RAND, "gefahr": "#e6a1a1", "pause": GELB}      # Knöpfe mit Rand und seine Farbe

    def __init__(self, eltern, text, befehl=None, art="sekundaer", gross=False, hinweis=None, grund=None):
        self.art = art
        bg, fg, hover = self.STILE[art]
        if art == "leise" and grund:
            bg = grund
        self._mit_rand = art in self.RAND
        super().__init__(eltern, text=text, bg=bg, fg=fg, cursor="hand2",
                         font=(SCHRIFT, 11 if gross else 9, "bold" if art in ("primaer", "erfolg", "stopp", "pause") or gross
                               else "normal"),
                         padx=18 if gross else 12, pady=8 if gross else 5, takefocus=1,
                         highlightthickness=1 if self._mit_rand else 0,
                         highlightbackground=self.RAND.get(art, KNOPF_RAND),
                         highlightcolor=AKZENT)
        self.normal, self.hover, self.schrift, self.befehl, self.aktiv = bg, hover, fg, befehl, True
        self.rand = self.cget("highlightbackground")
        self._hover_rand = {"sekundaer": AKZENT, "gefahr": ROT}.get(art, self.rand)
        self._hover_fg = {"sekundaer": AKZENT_DUNKEL}.get(art, fg)
        self.bind("<Enter>", self._rein)
        self.bind("<Leave>", self._raus)
        self.bind("<Button-1>", self._gedrueckt)
        self.bind("<Return>", lambda e: self.invoke())
        self.bind("<space>", lambda e: self.invoke())
        self.bind("<FocusIn>", lambda e: self.configure(highlightthickness=2, highlightbackground=AKZENT))
        self.bind("<FocusOut>", lambda e: self.configure(highlightthickness=1 if self._mit_rand else 0,
                                                         highlightbackground=self.rand))
        if hinweis:
            gui_dialoge.Hinweis(self, hinweis)

    # helle Knöpfe werden beim Klick tiefer blau, dunkle (blau, grün, rot) hellen auf (Nutzer 11.12.2026)
    GEDRUECKT = {"primaer": "#5b86c6", "sekundaer": "#bccfee", "gefahr": "#f6c9c9", "leise": "#d5deeb",
                 "erfolg": "#3f8f5c", "stopp": "#e05a5a", "pause": "#f0dc8a"}

    def _gedrueckt(self, _e=None):
        """Schritt 300 (Nutzer 11.12.2026: „Feedback für den Klick an allen Buttons“): kurz ein tieferes Blau, dann
        ausführen (die Farbe kehrt danach zum Darüberfahren bzw. normal zurück)."""
        if not self.aktiv:
            return
        self.configure(bg=self.GEDRUECKT.get(self.art, self.hover))
        self.update_idletasks()
        # Schritt 497 (Nutzer 20.12.2026, „Pause“ in „Ordner prüfen“: „TypeError: Knopf.__init__.<locals>.<lambda>()
        # missing 1 required positional argument: 'e'“): der Befehl kann den Knopf selbst zerstören und einen neuen bauen
        # (Pause → Fortsetzen). Mit self.after verschwand der Tcl-Befehl beim Zerstören, der neue Knopf bekam für seine
        # Tasten-Lambdas denselben Namen, und der Zeitgeber rief dann deren Lambda ohne Ereignis. Deshalb über das
        # Hauptfenster planen - der Befehl bleibt bis zum Aufruf bestehen.
        try:
            self._root().after(140, self._nach_druck)
        except tk.TclError:
            pass
        return self.invoke()

    def _nach_druck(self):
        try:
            if self.winfo_exists():
                self._raus_oder_rein()
        except tk.TclError:
            pass

    def _raus_oder_rein(self):
        try:
            x, y = self.winfo_pointerxy()
            drin = self.winfo_containing(x, y) is self
        except (tk.TclError, KeyError):
            drin = False
        (self._rein if drin else self._raus)()

    def _rein(self, _e=None):
        if self.aktiv:
            self.configure(bg=self.hover, highlightbackground=self._hover_rand, fg=self._hover_fg)

    def _grund(self):
        """Schritt 469: gesperrt sind farbige Knöpfe (blau, grün, rot) grau - sonst sähen sie noch bedienbar aus."""
        if not self.aktiv and self.art in ("primaer", "erfolg", "stopp", "pause"):
            return GESPERRT_GRUND
        return self.normal

    def _raus(self, _e=None):
        self.configure(bg=self._grund(), highlightbackground=self.rand, fg=self.schrift if self.aktiv else HELLGRAU)

    def invoke(self):
        if self.aktiv and self.befehl:
            return self.befehl()

    def sperren(self, gesperrt):
        """Ausgrauen und wieder freigeben."""
        self.aktiv = not gesperrt
        self.configure(fg=HELLGRAU if gesperrt else self.schrift, cursor="arrow" if gesperrt else "hand2",
                       takefocus=0 if gesperrt else 1, bg=self._grund())

    def farbe(self, art):
        """Art wechseln (z. B. Start blau -> Stoppen rot), ohne den Knopf neu zu bauen."""
        self.art = art
        self.normal, self.schrift, self.hover = self.STILE[art]
        # Schritt 485: „Pause“ hat einen Rand, „Start“ nicht - hatte der Knopf schon einmal einen Rand, bleibt er 1 px
        # dick (in der Farbe der Karte), sonst rückt der Knopf daneben beim Wechsel um 2 px
        dicke = 1 if art in self.RAND or int(str(self.cget("highlightthickness"))) else 0
        self._mit_rand = bool(dicke)
        self.rand = self.RAND.get(art, KARTE)
        self._hover_fg = self.schrift
        self._hover_rand = self.rand
        self.configure(bg=self._grund(), fg=self.schrift if self.aktiv else HELLGRAU,
                       highlightthickness=dicke, highlightbackground=self.rand)


def frage(eltern, text, grund=KARTE):
    """Kleines „?“ mit Hinweis beim Darüberfahren (statt langer Erklärtexte)."""
    l = tk.Label(eltern, text="?", font=(SCHRIFT, 8, "bold"), fg=AKZENT, bg=AKZENT_HELL, width=2,
                 cursor="question_arrow")
    gui_dialoge.Hinweis(l, text)
    return l


def karte(eltern, titel=None, hilfe=None, untertitel=None):
    """Weiße Karte mit dünnem Rand und fetter Überschrift. Inhalt in .innen."""
    # Schritt 399: highlightcolor - sonst wurde der Rand schwarz, sobald der Cursor in einem Feld der Karte stand
    rahmen = tk.Frame(eltern, bg=KARTE, highlightthickness=1, highlightbackground=RAND, highlightcolor=RAND)
    innen = tk.Frame(rahmen, bg=KARTE)
    innen.pack(fill="both", expand=True, padx=px(16), pady=(px(12), px(14)))
    if titel:
        kopf = tk.Frame(innen, bg=KARTE)
        kopf.pack(fill="x", pady=(0, px(8)))
        tk.Label(kopf, text=titel, font=(SCHRIFT, 11, "bold"), fg=TEXT, bg=KARTE).pack(side="left")
        if hilfe:
            frage(kopf, hilfe).pack(side="left", padx=8)
        if untertitel:
            tk.Label(innen, text=untertitel, font=(SCHRIFT, 9), fg=GRAU, bg=KARTE, justify="left",
                     wraplength=px(760)).pack(anchor="w", pady=(0, px(8)))
    rahmen.innen = innen
    return rahmen


class Rollbereich(tk.Frame):
    """Senkrecht rollbarer Bereich; Inhalt in .inhalt. Bildlauf und Rollbalken NUR, wenn der Inhalt größer ist als
    die Fläche (Nutzer 27.11.2026: „warum kann ich hier nach unten scrollen?“)."""

    def __init__(self, eltern, bg=BG, padding=0):
        super().__init__(eltern, bg=bg)
        self.cv = tk.Canvas(self, bg=bg, highlightthickness=0, borderwidth=0)
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview, style="Duenn.Vertical.TScrollbar")
        self.inhalt = tk.Frame(self.cv, bg=bg, padx=padding, pady=padding)
        self._fid = self.cv.create_window(0, 0, window=self.inhalt, anchor="nw")
        self.cv.configure(yscrollcommand=self.sb.set)
        self._sb_sichtbar = False
        self.cv.pack(side="left", fill="both", expand=True)
        self.inhalt.bind("<Configure>", lambda e: self._anpassen())
        self.cv.bind("<Configure>", self._breite)
        top = eltern.winfo_toplevel()
        if not getattr(top, "_fq_rollrad", False):            # Mausrad einmal je Fenster anmelden
            top._fq_rollrad = True
            self.bind_all("<MouseWheel>", Rollbereich._rad, add="+")

    def _breite(self, e):
        self.cv.itemconfigure(self._fid, width=e.width)
        self._anpassen()

    def passt(self):
        return self.inhalt.winfo_reqheight() <= self.cv.winfo_height() + 1

    def rollbar(self):
        return self._sb_sichtbar

    def _anpassen(self):
        try:
            hoehe = max(self.inhalt.winfo_reqheight(), self.cv.winfo_height())
            self.cv.configure(scrollregion=(0, 0, self.cv.winfo_width(), hoehe))
            # passt der Inhalt: er bekommt die ganze Fläche - Listen, die wachsen dürfen (rowconfigure weight), nutzen
            # sie (Nutzer 27.11.2026: Liste unter „Sicherungen“ blieb bei vier Zeilen stehen); sonst natürliche Höhe
            self.cv.itemconfigure(self._fid, height=self.cv.winfo_height() if self.passt() and
                                  self.cv.winfo_height() > 1 else 0)
            if self.passt():
                self.cv.yview_moveto(0)
                if self._sb_sichtbar:
                    self.sb.pack_forget()
                    self._sb_sichtbar = False
            elif not self._sb_sichtbar and self.cv.winfo_height() > 1:
                self.sb.pack(side="right", fill="y", padx=(px(6), 0), before=self.cv)
                self._sb_sichtbar = True
        except tk.TclError:
            pass

    @staticmethod
    def _rad(e):
        """Mausrad rollt den Bereich unter der Maus - außer über Elementen, die selbst rollen."""
        try:
            w = e.widget.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError, AttributeError):
            return
        if w is not None and w.winfo_class() in ("Text", "Treeview", "Listbox", "TCombobox"):
            return
        while w is not None and not isinstance(w, Rollbereich):
            if getattr(w, "_eigenes_rollen", False):    # rollt selbst (z. B. Liste „Gespeicherte Angaben“)
                return
            w = w.master
        if w is not None and w.rollbar() and w.cv.winfo_ismapped():
            w.cv.yview_scroll(-1 if e.delta > 0 else 1, "units")


def _runde_flaeche(cv, x0, y0, x1, y1, r, **kw):
    """Abgerundetes Rechteck auf einem Canvas (Polygon mit smooth) - Grundform der Tag-Chips."""
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    punkte = (x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1,
              x0, y1 - r, x0, y0 + r, x0, y0)
    return cv.create_polygon(punkte, smooth=True, **kw)


class TagChips(tk.Frame):
    """Schritt 298 (Nutzer 11.12.2026: „Mir gefällt das Design im Video“): Tags als Chips in Zeilen, die umbrechen -
    EIN Canvas wie die Kacheln im Tag-Editor. Wiederverwendbar (Tag-Editor, Nacharbeiten, Ordner-Angaben, Problemfotos).

    Einträge: dict mit schl (eindeutig), text, zusatz (z. B. „2/3“), art und fett (geschützter Tag).
    Arten: voll (in allen Fotos, dunkelblau), teil (nur in einigen, hellblau), neu (grün), weg (rot durchgestrichen,
    wird entfernt), person (grau), dazu (nur in einer Seite eines Vergleichs, grün umrandet), fehlt (rot umrandet),
    geerbt (weiß, blau umrandet: gilt vom übergeordneten Ordner - Schritt 337, nicht entfernbar).
    Mit × entfernen (bei_entfernen(liste der schl)), Klick markiert (Strg: dazu, Umschalt: Bereich), Doppelklick
    (bei_doppelklick(schl)), Rechtsklick (bei_rechtsklick(event, schl)), Entf entfernt die markierten.
    waehlbar=False: nur Anzeige (kein ×, keine Auswahl). max_zeilen=None: so hoch wie der Inhalt (ohne Rollbalken),
    sonst Rollbalken, wenn mehr Zeilen da sind; min_zeilen = angeforderte Höhe."""
    ENTFERNBAR = ("voll", "teil", "neu", "dazu")

    def __init__(self, eltern, bei_auswahl=None, bei_entfernen=None, bei_doppelklick=None, bei_rechtsklick=None,
                 waehlbar=True, min_zeilen=3, max_zeilen=4, grund=None, leer_text=""):
        grund = grund or KARTE
        super().__init__(eltern, bg=grund)
        self.grund, self.waehlbar, self.min_zeilen, self.max_zeilen = grund, waehlbar, min_zeilen, max_zeilen
        self.bei_auswahl, self.bei_entfernen = bei_auswahl, bei_entfernen
        self.bei_doppelklick, self.bei_rechtsklick = bei_doppelklick, bei_rechtsklick
        self.leer_text = leer_text
        self._eintraege, self._auswahl, self._flaechen, self._anker = [], [], [], None
        self.schrift = tkfont.Font(self, family=SCHRIFT, size=10)
        self.schrift_fett = tkfont.Font(self, family=SCHRIFT, size=10, weight="bold")
        self.schrift_weg = tkfont.Font(self, family=SCHRIFT, size=10, overstrike=1)
        self.schrift_klein = tkfont.Font(self, family=SCHRIFT, size=9)
        # markierter Chip: dezent kräftiger (Nutzer 11.12.2026) - Halbfett, wo vorhanden
        self.schrift_markiert = tkfont.Font(self, family=SCHRIFT + " Semibold", size=10)
        self.zeile = self.schrift.metrics("linespace") + px(10)          # Höhe eines Chips
        self.abstand = px(6)
        self.rand = px(2)
        # width klein: sonst fordert ein Canvas 10 cm an und macht die Spalte breiter (die Chips füllen die Breite)
        self.cv = tk.Canvas(self, bg=grund, highlightthickness=0, bd=0, takefocus=1 if waehlbar else 0,
                            height=self._hoehe_fuer(min_zeilen), width=px(160))
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview, style="Duenn.Vertical.TScrollbar")
        self.cv.configure(yscrollcommand=self.sb.set)
        self._sb_sichtbar = False
        self.cv.pack(side="left", fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: (e.width, e.height) != getattr(self, "_groesse", None) and self._zeichnen())
        self.cv.bind("<MouseWheel>", self._rad)
        if waehlbar:
            self.cv.bind("<ButtonPress-1>", self._klick)
            self.cv.bind("<Double-Button-1>", self._doppel)
            self.cv.bind("<Button-3>", self._rechts)
            self.cv.bind("<Delete>", lambda e: self._entfernen(self.auswahl()))
            self.cv.bind("<Motion>", self._zeiger)

    # ---------- Daten
    def zeige(self, eintraege):
        """Neue Einträge zeigen; markierte bleiben markiert, soweit es sie noch gibt."""
        self._eintraege = [dict(e) for e in eintraege]
        da = {e["schl"] for e in self._eintraege}
        self._auswahl = [s for s in self._auswahl if s in da]
        self._zeichnen()

    def eintraege(self):
        return [dict(e) for e in self._eintraege]

    def eintrag(self, schl):
        return next((dict(e) for e in self._eintraege if e["schl"] == schl), None)

    def auswahl(self):
        """Markierte Schlüssel in der Reihenfolge der Anzeige."""
        return [e["schl"] for e in self._eintraege if e["schl"] in self._auswahl]

    def auswahl_setzen(self, *schl):
        """Markieren (wie Treeview.selection_set) und bei_auswahl melden."""
        da = {e["schl"] for e in self._eintraege}
        self._auswahl = [s for s in schl if s in da]
        self._anker = self._auswahl[-1] if self._auswahl else None
        self._zeichnen()
        if self.bei_auswahl:
            self.bei_auswahl()

    # ---------- Zeichnen
    def _hoehe_fuer(self, zeilen):
        return int(zeilen * self.zeile + max(zeilen - 1, 0) * self.abstand + 2 * self.rand)

    def _farben(self, art):
        """(Grund, Schrift, Zusatz/×, Rand) je Art - Ampel: grün neu, rot entfernt, blau Tag."""
        return {"voll": (AKZENT, "white", "#c9d8f0", None),
                "teil": (AKZENT_HELL, AKZENT_DUNKEL, GRAU, None),
                "neu": (GRUEN, "white", "#cfe9d8", None),
                "weg": (ROT_HELL, ROT, ROT, None),
                "person": (SEITE, GRAU, HELLGRAU, None),
                "dazu": (GRUEN_HELL, GRUEN, GRUEN, GRUEN),
                "fehlt": (ROT_HELL, ROT, ROT, ROT),
                "geerbt": (KARTE, AKZENT_DUNKEL, GRAU, AKZENT)}.get(art, (AKZENT_HELL, AKZENT_DUNKEL, GRAU, None))

    def _masse(self, e):
        f = self.schrift_weg if e.get("art") == "weg" else (self.schrift_fett if e.get("fett") else self.schrift)
        if e["schl"] in self._auswahl and e.get("art") != "weg" and not e.get("fett"):
            f = self.schrift_markiert
        b = px(12) + f.measure(e["text"]) + px(12)
        if e["schl"] in self._auswahl:                      # Häkchen vor dem Namen (Nutzer 11.12.2026)
            b += self.schrift_fett.measure("✓") + px(5)
        if e.get("zusatz"):
            b += px(6) + self.schrift_klein.measure(e["zusatz"])
        mit_x = self.waehlbar and e.get("art") in self.ENTFERNBAR and self.bei_entfernen is not None
        if mit_x:
            b += px(4) + self.schrift_fett.measure("×") + px(4)
        return f, b, mit_x

    def _zeichnen(self):
        cv = self.cv
        try:
            breite = cv.winfo_width()
        except tk.TclError:
            return

        self._groesse = (breite, cv.winfo_height())
        if breite <= 1:
            breite = cv.winfo_reqwidth() if cv.winfo_reqwidth() > 1 else px(400)   # cget("width") kann „10c“ sein
        cv.delete("all")
        self._flaechen = []
        x = y = self.rand
        rechts = breite - self.rand
        if not self._eintraege and self.leer_text:
            cv.create_text(px(6), px(6), text=self.leer_text, anchor="nw", fill=GRAU, font=self.schrift,
                           width=max(breite - px(12), 50))
        for e in self._eintraege:
            f, b, mit_x = self._masse(e)
            if x > self.rand and x + b > rechts:
                x, y = self.rand, y + self.zeile + self.abstand
            grund, schrift, zusatz, rand = self._farben(e.get("art"))
            gewaehlt = e["schl"] in self._auswahl
            if gewaehlt:     # Nutzer 11.12.2026 („Tag und markierter Tag fast nicht zu unterscheiden“): wie die
                # markierten Kacheln hellblau mit blauem Rand, dazu ein Häkchen vor dem Namen
                grund, schrift, zusatz, rand = CHIP_MARKIERT, AKZENT_DUNKEL, AKZENT_DUNKEL, AKZENT
            _runde_flaeche(cv, x, y, x + b, y + self.zeile, self.zeile / 2, fill=grund,
                           outline=rand or grund, width=2 if rand else 1)
            tx = x + px(12)
            if gewaehlt:
                cv.create_text(tx, y + self.zeile / 2, text="✓", anchor="w", fill=AKZENT, font=self.schrift_fett)
                tx += self.schrift_fett.measure("✓") + px(5)
            cv.create_text(tx, y + self.zeile / 2, text=e["text"], anchor="w", fill=schrift, font=f)
            tx += f.measure(e["text"])
            if e.get("zusatz"):
                cv.create_text(tx + px(6), y + self.zeile / 2, text=e["zusatz"], anchor="w", fill=zusatz,
                               font=self.schrift_klein)
                tx += px(6) + self.schrift_klein.measure(e["zusatz"])
            x_bereich = None
            if mit_x:
                cv.create_text(tx + px(4), y + self.zeile / 2, text="×", anchor="w", fill=zusatz,
                               font=self.schrift_fett)
                x_bereich = tx                              # ab hier: Klick = entfernen
            self._flaechen.append((e["schl"], x, y, x + b, y + self.zeile, x_bereich))
            x += b + self.abstand
        hoehe = (y + self.zeile + self.rand) if self._eintraege else self._hoehe_fuer(1)
        cv.configure(scrollregion=(0, 0, breite, hoehe))
        if self.max_zeilen is None:                          # so hoch wie der Inhalt
            soll = max(hoehe, self._hoehe_fuer(self.min_zeilen))
            if cv.winfo_reqheight() != soll:
                cv.configure(height=soll)
            return
        zuviel = cv.winfo_height() > 1 and hoehe > cv.winfo_height() + 1
        if zuviel and not self._sb_sichtbar:
            self.sb.pack(side="right", fill="y", before=cv)
            self._sb_sichtbar = True
        elif not zuviel and self._sb_sichtbar:
            self.sb.pack_forget()
            self._sb_sichtbar = False
            cv.yview_moveto(0)

    # ---------- Maus und Tastatur
    def _bei(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        for f in self._flaechen:
            if f[1] <= x <= f[3] and f[2] <= y <= f[4]:
                return f, x
        return None, x

    def _zeiger(self, e):
        f, x = self._bei(e)
        self.cv.configure(cursor="hand2" if f else "")

    def _klick(self, e):
        self.cv.focus_set()
        f, x = self._bei(e)
        if not f:
            return
        schl = f[0]
        if f[5] is not None and x >= f[5]:
            self._entfernen([schl])
            return
        if e.state & 0x0004:                                  # Strg: dazu/weg
            neu = [s for s in self._auswahl if s != schl] if schl in self._auswahl else self._auswahl + [schl]
        elif e.state & 0x0001 and self._anker:               # Umschalt: Bereich
            reihe = [x["schl"] for x in self._eintraege]
            a, b = sorted((reihe.index(self._anker), reihe.index(schl))) if self._anker in reihe else (0, 0)
            neu = reihe[a:b + 1]
        else:
            neu = [schl]
        anker = self._anker if e.state & 0x0001 else schl
        self.auswahl_setzen(*neu)
        self._anker = anker

    def _doppel(self, e):
        f, x = self._bei(e)
        if f and self.bei_doppelklick and (f[5] is None or x < f[5]):
            self.bei_doppelklick(f[0])

    def _rechts(self, e):
        f, _x = self._bei(e)
        if not f:
            return
        if f[0] not in self._auswahl:
            self.auswahl_setzen(f[0])
        if self.bei_rechtsklick:
            self.bei_rechtsklick(e, f[0])

    def _entfernen(self, schl):
        if schl and self.bei_entfernen:
            self.bei_entfernen(list(schl))

    def _rad(self, e):
        """Mausrad: selbst rollen, wenn mehr Zeilen da sind; in einem Textfeld eingebettet rollt das Textfeld."""
        schritt = -1 if e.delta > 0 else 1
        if self._sb_sichtbar:
            self.cv.yview_scroll(schritt, "units")
        elif isinstance(self.master, tk.Text):
            self.master.yview_scroll(schritt * 2, "units")
        else:
            return None                                      # Rollbereich darunter rollt (bind_all)
        return "break"


class TagEingabe(tk.Frame):
    """Schritt 299 (Nutzer 11.12.2026: Chips auch bei „Feste Tags & Ort je Ordner“): Tags als Chips mit × und darunter
    ein Feld für neue Tags (Enter oder Komma fügt hinzu). Die Variable var bleibt die Quelle (Text „A, B, C“) - wer sie
    setzt, sieht die Chips gleich; vor dem Lesen uebernehmen() aufrufen (noch getippter Text kommt dazu)."""

    def __init__(self, eltern, var, grund=None, umbenennen=None):
        grund = grund or KARTE
        super().__init__(eltern, bg=grund)
        self.var = var
        self.umbenennen = umbenennen     # Schritt 368: Doppelklick auf einen eigenen Chip -> umbenennen(text)
        self.geerbt = []                 # Schritt 337: [(Text, Ordnername)] - vom übergeordneten Ordner, nur Anzeige
        self.basis = None                # Schritt 357: gespeicherter Stand - Entferntes bleibt rot sichtbar
        self.chips = TagChips(self, bei_entfernen=self._weg, bei_doppelklick=self._zurueck, min_zeilen=1,
                              max_zeilen=None, grund=grund)
        if umbenennen:                   # Schritt 368: ein Hinweis für beides (Umbenennen, geerbte Einträge)
            self._geerbt_hinweis = gui_dialoge.Hinweis(self.chips.cv, _stil_text("umbenennen_hinweis") + " "
                                                       + _stil_text("geerbt_hinweis"))
        self.feld_var = tk.StringVar()
        self.feld = ttk.Entry(self, textvariable=self.feld_var, style="Eingabe.TEntry")    # hellblau = hier eintippen
        self.feld.einfuege_trenner = ", "       # Schritt 435: eine kopierte Liste (je Zeile ein Tag) wird zu einzelnen Tags
        self.feld.pack(fill="x")
        self.feld.bind("<Return>", lambda e: self.uebernehmen())
        # Schritt 406 (Nutzer 16.12.2026: „12“ getippt, „Speichern“ gedrückt, trotzdem „noch nicht gespeichert“): der Klick
        # nimmt dem Feld den Fokus; wurde der Text sofort zum Chip, rutschte der Knopf unter der gedrückten Maus weg und
        # der Klick ging verloren. Ist die Maustaste gedrückt, erst nach dem Loslassen übernehmen.
        self._maus_unten = False
        self.feld.bind("<FocusOut>", self._fokus_weg, add="+")
        fenster = self.winfo_toplevel()
        fenster.bind("<ButtonPress-1>", lambda e: setattr(self, "_maus_unten", True), add="+")
        fenster.bind("<ButtonRelease-1>", self._maus_los, add="+")
        self.feld_var.trace_add("write", lambda *_: "," in self.feld_var.get() and self.uebernehmen())
        gui_dialoge.Hinweis(self.feld, _stil_text("tag_eingabe_hinweis"))
        self.weg_zeile = tk.Label(self, text=_stil_text("weg_hinweis"), font=(SCHRIFT, 8), fg=ROT, bg=grund,
                                  anchor="w", justify="left", wraplength=px(420))
        self._spur = var.trace_add("write", lambda *_: self._zeigen())
        self.bind("<Destroy>", lambda e: e.widget is self and self._spur_weg(), add="+")
        self._zeigen()

    def _fokus_weg(self, _=None):
        """Feld verlassen: Getipptes übernehmen - bei gedrückter Maustaste erst nach dem Loslassen (Schritt 406)."""
        # after_idle: die Meldung „Fokus weg“ kann vor der Bindung des Fensters für denselben Klick kommen
        self.after_idle(self._uebernehmen_wenn_los)

    def _uebernehmen_wenn_los(self):
        try:
            if not self._maus_unten and self.winfo_exists() and self.focus_get() is not self.feld:
                self.uebernehmen()
        except (tk.TclError, KeyError):                  # Fenster zu; KeyError: Fokus in einer Auswahlliste (Tk)
            pass

    def _maus_los(self, _=None):
        self._maus_unten = False
        try:
            if self.winfo_exists():
                self.after_idle(self._uebernehmen_wenn_los)      # nach dem Befehl des Knopfes
        except tk.TclError:
            pass

    def _spur_weg(self):
        try:
            self.var.trace_remove("write", self._spur)
        except (tk.TclError, ValueError):
            pass

    def tags(self):
        return [t.strip() for t in self.var.get().split(",") if t.strip()]

    def geerbt_setzen(self, eintraege):
        """Schritt 337 (Nutzer 13.12.2026: „Sollte in den Unterordnern nicht der übergeordnete Album-Tag auch erscheinen
        - wenn er doch für alle Fotos gilt?“): geerbte Einträge [(Text, Ordnername)] vor den eigenen zeigen - umrandet,
        „von „Ordner““, ohne ×. Sie gehören nicht zur Variable (gespeichert wird nur, was der Ordner selbst hat)."""
        self.geerbt = [(str(t), str(o)) for t, o in eintraege or ()]
        if self.geerbt and not getattr(self, "_geerbt_hinweis", None):
            self._geerbt_hinweis = gui_dialoge.Hinweis(self.chips.cv, _stil_text("geerbt_hinweis"))
        self._zeigen()

    def basis_setzen(self, liste):
        """Schritt 357 (Nutzer 13.12.2026: „sollte der Chip „Dezember“ nicht rot markiert werden und nicht einfach
        verschwinden, bevor es gespeichert oder geschrieben wird?“): der gespeicherte Stand - was davon entfernt wird,
        bleibt bis zum Speichern rot durchgestrichen stehen (Doppelklick holt es zurück)."""
        self.basis = [str(t) for t in liste or []]
        self._zeigen()

    def entfernte(self):
        eigen = {t.lower() for t in self.tags()}
        return [t for t in (self.basis or []) if t.lower() not in eigen]

    def _zurueck(self, schl):
        if str(schl).startswith("weg:"):
            t = next((t for t in self.entfernte() if "weg:" + t.lower() == schl), None)
            if t:
                self.var.set(", ".join(self.tags() + [t]))
        elif self.umbenennen and not str(schl).startswith("geerbt:"):
            t = next((t for t in self.tags() if t.lower() == schl), None)
            if t:
                self.umbenennen(t)

    def _zeigen(self):
        tags = self.tags()
        eigen = {t.lower() for t in tags}
        geerbt = [{"schl": "geerbt:" + t.lower(), "text": t, "art": "geerbt",
                   "zusatz": _stil_text("geerbt_von", ordner=o)} for t, o in self.geerbt if t.lower() not in eigen]
        weg = [{"schl": "weg:" + t.lower(), "text": t, "art": "weg"} for t in self.entfernte()]
        self.chips.zeige(geerbt + [{"schl": t.lower(), "text": t, "art": "voll"} for t in tags] + weg)
        # ohne Tags keine leere Chip-Zeile (Nutzer-Bild 11.12.2026: Lücke zwischen „Feste Tags:“ und dem Feld)
        if (tags or geerbt or weg) and not self.chips.winfo_manager():
            self.chips.pack(fill="x", pady=(0, px(4)), before=self.feld)
        elif not (tags or geerbt or weg) and self.chips.winfo_manager():
            self.chips.pack_forget()
        if weg and not self.weg_zeile.winfo_manager():
            self.weg_zeile.pack(fill="x", pady=(px(2), 0))
        elif not weg and self.weg_zeile.winfo_manager():
            self.weg_zeile.pack_forget()

    def _weg(self, schl):
        weg = set(schl)
        self.var.set(", ".join(t for t in self.tags() if t.lower() not in weg))

    def uebernehmen(self):
        """Getippte Tags (auch mehrere mit Komma) übernehmen - doppelte (ohne Groß-/Kleinschreibung) nicht."""
        neu = [" ".join(t.split()) for t in self.feld_var.get().split(",") if t.strip()]
        if not neu:
            if self.feld_var.get():
                self.feld_var.set("")
            return
        tags = self.tags()
        da = {t.lower() for t in tags}
        for t in neu:
            if t.lower() not in da:
                tags.append(t)
                da.add(t.lower())
        self.feld_var.set("")
        self.var.set(", ".join(tags))


def namen_fragen(eltern, titel, bisher, label, wert, weiter, pruefen, hinweis=None):
    """Schritt 367/368: kleines Eingabefenster im Programmstil (statt des Windows-Fensters mit „OK/Cancel“) -
    Überschrift, bisheriger Name klein, hellblaues Feld mit ✎, „Weiter“ (grau, solange pruefen(text) None liefert)
    und „Abbrechen“; Enter/Esc. Gibt pruefen(text) zurück oder None."""
    w = tk.Toplevel(eltern)
    w.withdraw()
    w.title(titel)
    w.transient(eltern)
    w.resizable(False, False)
    karten_stil(w)
    r = ttk.Frame(w, padding=(16, 14, 16, 12))
    r.pack(fill="both", expand=True)
    grund = str(ttk.Style().lookup("TFrame", "background")) or KARTE
    tk.Label(r, text=titel, font=(SCHRIFT, 13, "bold"), fg=TITEL_BLAU, bg=grund).pack(anchor="w", pady=(0, 2 if bisher else 10))
    if bisher:
        ttk.Label(r, text=bisher, foreground=GRAU).pack(anchor="w", pady=(0, 10))
    zeile = ttk.Frame(r)
    zeile.pack(fill="x")
    ttk.Label(zeile, text=("✎ " + label).strip()).pack(side="left", padx=(0, 6))
    var = tk.StringVar(value=wert)
    feld = ttk.Entry(zeile, textvariable=var, width=36, style="Eingabe.TEntry")
    feld.pack(side="left", fill="x", expand=True)
    if hinweis:
        gui_dialoge.Hinweis(feld, hinweis)
    knoepfe = ttk.Frame(r)
    knoepfe.pack(anchor="e", pady=(14, 0))
    erg = {"wert": None}

    def ok(_=None):
        n = pruefen(var.get())
        if n:
            erg["wert"] = n
            w.destroy()
    b_weiter = ttk.Button(knoepfe, text=weiter, command=ok)
    b_weiter.pack(side="left", padx=(0, 8))
    ttk.Button(knoepfe, text=ft_sprache.text("allgemein", "abbrechen"), command=w.destroy).pack(side="left")

    def schalten(*_):
        an = bool(pruefen(var.get()))
        b_weiter.configure(state="normal" if an else "disabled", style="Primaer.TButton" if an else "TButton")
    var.trace_add("write", schalten)
    schalten()
    w.bind("<Return>", ok)
    w.bind("<Escape>", lambda e: w.destroy())
    gui_dialoge.fenster_mittig(w, eltern)
    w.deiconify()
    feld.focus_set()
    feld.select_range(0, "end")
    try:
        gui_dialoge.dialog_vorne_halten(w, eltern)  # externe Prüfung 15.12.2026: Schritt-145-Schutz
    except tk.TclError:
        pass
    w.wait_window()
    return erg["wert"]


def chips_im_text(textfeld, tags, art="teil", einzug=0):
    """Schritt 299: Tags als Chips IN einem Textfeld (Nacharbeiten, Problemfotos) - als eingebettetes Element, nur
    Anzeige. Gibt den Baustein zurück (das Textfeld hält ihn; beim Leeren des Feldes wird er zerstört)."""
    try:
        breite = textfeld.winfo_width()
    except tk.TclError:
        breite = 1
    breite = max((breite if breite > 1 else px(420)) - px(30) - einzug, px(200))
    c = TagChips(textfeld, waehlbar=False, min_zeilen=1, max_zeilen=None, grund=textfeld.cget("bg"))
    c.cv.configure(width=breite)
    c.zeige([{"schl": f"{i}:{t.lower()}", "text": t, "art": art} for i, t in enumerate(tags)])
    textfeld.window_create("end", window=c, padx=einzug, pady=px(2))
    return c


def info_kasten(eltern, titel, text="", grund=None):
    """Schritt 298 (Nutzer 11.12.2026: grauer Hinweis „geht etwas unter“): blauer Info-Kasten mit gezeichnetem „i“
    (Blau = Info/Empfehlung, Designregel 9), fetter Satz + kleiner Handlungssatz. Texte später mit .setzen()."""
    k = tk.Frame(eltern, bg=AKZENT_HELL, highlightthickness=1, highlightbackground="#b9cdea", padx=px(10),
                 pady=px(7))
    d = px(20)
    c = tk.Canvas(k, width=d, height=d, highlightthickness=0, bd=0, bg=AKZENT_HELL)
    c.create_oval(1, 1, d - 1, d - 1, fill=AKZENT, outline=AKZENT)
    c.create_text(d / 2, d / 2, text="i", fill="white", font=(SCHRIFT, 10, "bold"))
    c.pack(side="left", anchor="n", pady=(1, 0))
    rechts = tk.Frame(k, bg=AKZENT_HELL)
    rechts.pack(side="left", fill="x", expand=True, padx=(px(8), 0))
    k.titel = tk.Label(rechts, text=titel, font=(SCHRIFT, 9, "bold"), fg=TEXT, bg=AKZENT_HELL, anchor="w",
                       justify="left")
    k.titel.pack(anchor="w")
    k.text = tk.Label(rechts, text=text, font=(SCHRIFT, 9), fg=GRAU, bg=AKZENT_HELL, anchor="w", justify="left",
                      wraplength=px(360))
    if text:
        k.text.pack(anchor="w")

    def setzen(titel, text=""):
        k.titel.configure(text=titel)
        k.text.configure(text=text)
        if text:
            k.text.pack(anchor="w")
        else:
            k.text.pack_forget()
    k.setzen = setzen
    return k


def lade_logo(pfad, groesse):
    """Logo aus dem Programmsymbol (Fotiqueta.ico enthält das Logo des Nutzers in 256 px) - abgerundet."""
    if Image is None or not pfad:
        return None
    try:
        with Image.open(pfad) as b:
            if hasattr(b, "ico"):
                b.size = max(b.ico.sizes())
            b = b.convert("RGBA").resize((groesse, groesse), Image.LANCZOS)
    except (OSError, ValueError):
        return None
    maske = Image.new("L", (groesse, groesse), 0)
    ImageDraw.Draw(maske).rounded_rectangle([0, 0, groesse - 1, groesse - 1], radius=int(groesse * 0.22), fill=255)
    b.putalpha(maske)
    return ImageTk.PhotoImage(b)


# Seiten der neuen Oberfläche: Schlüssel, Symbol, Titel, Untertitel, Gruppe in der Seitenleiste (Schlüssel)
# Schritt 212: Titel/Untertitel aus der Sprachdatei; die Gruppe ist ein Schlüssel, ihr Anzeigetext steht in GRUPPEN
SEITEN = tuple((schl, symbol, _stil_text("seiten", schl, "titel"), _stil_text("seiten", schl, "untertitel"), gruppe)
               # Schritt 307 (Nutzer 11.12.2026): Workflow in der Reihenfolge der Arbeit - erst „Ordner bereinigen“,
               # dann „Ordner-Angaben“ (feste Tags & Ort je Ordner, vorher Dialog), dann taggen; Werkzeuge: Sicherungen
               # Schritt 311 (Nutzer 11.12.2026): Bereinigen und Ordner-Angaben sind Vorarbeit -> eigene Gruppe
               for schl, symbol, gruppe in (("pruefen", "🔍", "vorarbeit"),          # Schritt 430
                                            ("bereinigen", "🗂", "vorarbeit"), ("ordnerangaben", "📌", "vorarbeit"),
                                            ("taggen", "🏷", "workflow"), ("gesichter", "☺", "workflow"),
                                            ("haustiere", "🐾", "workflow"),        # Schritt 188
                                            # Schritt 310 (Nutzer 11.12.2026): „Tags bearbeiten“ ist Nacharbeit, kein
                                            # Workflow-Schritt -> eigene Gruppe
                                            ("tageditor", "✎", "nacharbeit"),
                                            ("alben", "🖼", "nacharbeit"),           # Schritt 340
                                            ("sicherungen", "⟲", "werkzeuge"),
                                            ("system", "⚙", "system")))
GRUPPEN = {g: _stil_text("gruppen", g) for g in ("vorarbeit", "workflow", "nacharbeit", "werkzeuge", "system")}
# Schritt 163 (Nutzer 28.11.2026: „sieht doch zu sehr nach einer Blume aus“): „⚙“ aus Segoe UI hat runde Zacken -
# das Zahnrad der Windows-Symbolschrift (wie in den Windows-Einstellungen) ist eindeutig. „⚙“ bleibt der Rückfall.
ZAHNRAD = ""
SYMBOL_SCHRIFTEN = ("Segoe Fluent Icons", "Segoe MDL2 Assets")     # Windows 11 bzw. Windows 10


def symbol_schrift(widget, groesse):
    """Schrift mit den Windows-Symbolen oder None, wenn keine da ist."""
    try:
        vorhanden = set(tkfont.families(widget))
    except Exception:
        return None
    return next(((f, groesse) for f in SYMBOL_SCHRIFTEN if f in vorhanden), None)


def seiten_symbol(widget, schl, symbol, groesse):
    """(Text, Schrift) des Symbols einer Seite - Seitenleiste und Seitenkopf gleich (Schritt 164)."""
    if schl == "system":
        f = symbol_schrift(widget, groesse)
        if f:
            return ZAHNRAD, f
    return symbol, (SCHRIFT, groesse)


def symbol_breite(widget, schrift, zeichen=3):
    """Label-Breite (in Zeichen DIESER Schrift), die so breit ist wie `zeichen` Zeichen der Programmschrift -
    sonst steht das Symbol schmaler und der Text daneben rückt nach links."""
    try:
        soll = tkfont.Font(widget, font=(SCHRIFT, schrift[1])).measure("0") * zeichen
        einheit = tkfont.Font(widget, font=schrift).measure("0")
        return max(1, round(soll / einheit)) if einheit else zeichen
    except Exception:
        return zeichen


UNTERREITER = tuple((s, _stil_text("unterreiter", s)) for s in ("durchlauf", "ki", "tags", "meta"))
MODI = tuple((m, _stil_text("modi", m, "titel"), _stil_text("modi", m, "text")) for m in ("normal", "vergleich", "analyse"))
# Schritt 363 (Nutzer 13.12.2026: „eine weitere Zahl neben 580 einfügen und runterzählen … der Fortschritt muss derzeit
# gesucht werden“): „Noch zu tun“ zählt herunter (blau); „Ohne Tags“ ist Bestand und darum dunkel statt blau
# Schritt 421 (Nutzer 16.12.2026: „Alle / was fehlt / Restzeit / alle Getaggten / alle anderen / Sek. pro Bild“)
KPI_IM_LAUF = ("noch", "rest", "je")
KPI = tuple((s, _stil_text("kpi", s), farbe) for s, farbe in (("gesamt", TEXT), ("noch", AKZENT), ("rest", AKZENT),
                                                    ("getaggt", GRUEN), ("offen", TEXT), ("je", AKZENT)))    # Schritt 415: was sich im Lauf ändert, blau
EINKLAPPEN_TEXT_NEU = {True: _stil_text("einklappen"), False: _stil_text("ausklappen")}    # eingeklappt: Knopf hervorgehoben
# Schritt 152: im Modus ausgegraut (zusätzlich: „Vergleichsmodus: Bezeichnung“ außerhalb des Vergleichsmodus und bei
# „Nur analysieren“ alles unter KI & Kontext, Schlagwörter, Metadaten außer dem CSV-Bericht - gui_haupt.gesperrte_felder)
MODUS_AUS = {"vergleich": ("IPTC_NORMGERECHT",
                          # Schritt 281 (Nutzer 07.12.2026): der Kern prüft es im Vergleich ausdrücklich nicht
                          "GLEICHES_MODELL_UEBERSPRINGEN"),
             # Schritt 281: „Nur analysieren“ liest nur vorhandene Metadaten - der Kern bricht vor allen Überspringen-
             # Prüfungen und der Bildprüfung ab, Orte löst er nicht auf
             "analyse": ("PROBELAUF_AKTIV", "PROBELAUF_ANZAHL", "BEREITS_GETAGGTE_UEBERSPRINGEN",
                         "EXIFTOOL_MARKER_UEBERSPRINGEN", "GLEICHES_MODELL_UEBERSPRINGEN", "PROBLEMBILDER_UEBERSPRINGEN",
                         "UNSCHAERFE_HINWEIS", "UNSCHAERFE_GRENZE", "GPS_ZU_ORT_AUFLOESEN", "GPS_ORT_AN_KI", "GEO_MAX_FEHLER",
                         "ORTSNAMEN_VORSILBEN_ENTFERNEN")}
# Bisherige Reiternamen -> Seite und Unterreiter der neuen Oberfläche (Fenster-Merker, Hinweise, Tests).
# Schritt 212: interne Namen (gespeichert im Fenster-Merker), werden NICHT übersetzt und nicht angezeigt.
REITER_ORT = {"Fotos taggen": ("taggen", "durchlauf"), "KI-Einstellungen": ("taggen", "ki"),
              "Schlagwörter": ("taggen", "tags"), "Metadaten schreiben": ("taggen", "meta"),
              "Gesichter": ("gesichter", None), "Haustiere": ("haustiere", None), "Tag-Editor": ("tageditor", None),
              "Sicherungen": ("sicherungen", None), "Ordner bereinigen": ("bereinigen", None),
              "Ordner-Angaben": ("ordnerangaben", None),                                       # Schritt 307
              "Ordner prüfen": ("pruefen", None),                                               # Schritt 430
              "Alben": ("alben", None),                                                         # Schritt 340
              "Technik & System": ("system", None)}


# Schritt 505: Tk hängt unter Windows ab ~4.500 gleichzeitig angezeigten Bildern und stürzt ab (am PC geprüft,
# 22.12.2026: Tag-Editor mit 14.183 Fotos, nachgestellt ohne Fotiqueta). Kachel-Fenster halten deshalb nur die
# Vorschaubilder um den sichtbaren Teil herum.
VORSCHAU_SCHIRME_LADEN = 1          # so viele Bildschirmhöhen über/unter dem sichtbaren Teil vorab laden
VORSCHAU_SCHIRME_HALTEN = 2         # was weiter weg ist, wird freigegeben
VORSCHAU_HOECHSTENS = 2000          # harte Obergrenze, falls Fenster/Bildschirm sehr groß sind


def kachel_bereich(cv, kh, spalten, anzahl, schirme=0):
    """Schritt 505: Bereich [von, bis) der Kachel-Nummern, die im sichtbaren Teil des Canvas liegen - erweitert um
    'schirme' Bildschirmhöhen nach oben und unten. kh = Kachelhöhe mit Abstand, Kacheln zeilenweise ab Nummer 0."""
    try:
        h = max(1, cv.winfo_height())
        oben = cv.canvasy(0)
    except (tk.TclError, AttributeError):
        return 0, 0
    kh, spalten = max(1, kh), max(1, spalten)
    r0 = max(0, int((oben - schirme * h) // kh))
    r1 = int((oben + h + schirme * h) // kh) + 1
    von, bis = min(anzahl, r0 * spalten), min(anzahl, r1 * spalten)
    if bis - von > VORSCHAU_HOECHSTENS:                       # zur Mitte hin kürzen
        mitte = min(anzahl, int((oben + h / 2) // kh) * spalten)
        von = max(0, mitte - VORSCHAU_HOECHSTENS // 2)
        bis = min(anzahl, von + VORSCHAU_HOECHSTENS)
    return von, bis
