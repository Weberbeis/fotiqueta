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
import gui_dialoge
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
            w = w.master
        if w is None or selbst_rollend or not w.rollbar():
            return
        w.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")


FENSTER_BREITE = 1200                    # Startbreite (wird auf kleinen Bildschirmen begrenzt)


TEILER_MIN_OBEN = 60                     # Schritt 58: Reiterleiste bleibt beim Ziehen sichtbar


TEILER_MIN_UNTEN = 200                   # Startleiste, Statuszeile, Fortschritt und einige Zeilen Ausgabe


REITER_SCHRIFT = ("Segoe UI", 9)         # wie die übrige Oberfläche (vorher 10 - nahm unnötig Breite weg)


REITER_ABSTAND = (12, 5)                 # Innenabstand der Reiter (waagrecht, senkrecht)


def _stil_text(*pfad):
    """Schritt 212 (Regel 8): Anzeigetext aus sprachen\\<sprache>\\stil.json - beim Laden des Moduls gelesen,
    eine andere Sprache gilt also nach einem Neustart (Phase 3)."""
    return ft_sprache.text("stil", *pfad)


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
    for stil, farbe, maus in (("Start.TButton", START_BLAU, START_BLAU_MAUS),
                              ("Stopp.TButton", STOPP_ROT, STOPP_ROT_MAUS)):
        st.layout(stil, [("Farbknopf.border", {"sticky": "nswe", "border": "1", "children": [
            ("Button.focus", {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})]})]})]})])
        st.configure(stil, font=("Segoe UI", 10, "bold"), padding=(18, 5), anchor="center", relief="flat",
                     borderwidth=1, background=farbe, foreground="white")
        st.map(stil, background=[("disabled", KNOPF_GESPERRT), ("active", maus)],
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
AKZENT_RGB = (42, 94, 168)
TITEL_BLAU = "#1f4b8f"                 # tiefes Blau wie Logo/aktiver Eintrag: Name im Kopf, Seitentitel
REITER_TEXT = "#3b4659"                # Unterreiter/Umschalter ohne Auswahl (dunkler als GRAU: Kontrast)
SEG_GRUND = "#dde3ee"
SEG_HOVER = "#cdd6e5"
SEG_RAND = "#c9d1df"
GRUEN, GRUEN_HELL = "#166534", "#e7f6ec"   # Schilder mit Kontrast über 4,5:1 (externe Prüfung 27.11.2026)
ROT, ROT_HELL = "#c62828", "#fde8e8"       # Farbsinn: ROT = Fehler/Gefahr/offen, WARN = Warnung/veraltet
WARN, WARN_HELL = "#b45309", "#fff7e0"
GELB, GELB_HELL = "#d4a106", "#fdf6d3"   # Schritt 279: Ampel (rot/gelb/grün) - gelb nur Punkt + Fläche, Schrift dunkel
KNOPF_GRUND, KNOPF_RAND = "#f1f4f9", "#b6c0cf"      # normale Knöpfe mit Kontrast (Nutzer 27.11.2026)
KNOPF_HOVER = "#d5deeb"
KPI_GRUND = "#f7f9fc"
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


def richte_neuen_stil_ein(root):
    """ttk-Thema „clam“ mit den Farben der neuen Oberfläche. Häkchen und Auswahlknöpfe ALLER ttk-Elemente bekommen
    die gezeichneten Bilder - so sehen auch die übernommenen Inhalte der alten Reiter gleich modern aus."""
    skalierung(root)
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
    st.map("TButton", background=[("disabled", "#f3f4f6"), ("pressed", SEG_HOVER), ("active", KNOPF_HOVER)],
           bordercolor=[("active", AKZENT), ("focus", AKZENT)], foreground=[("disabled", HELLGRAU),
                                                                           ("active", AKZENT_DUNKEL)],
           lightcolor=[("active", KNOPF_HOVER)], darkcolor=[("active", KNOPF_HOVER)])
    # Hauptknopf (blau) und Gefahren-Knopf (rote Schrift) für ttk-Knöpfe, die gesperrt werden können (state) - 3c, Prototyp
    st.configure("Primaer.TButton", background=AKZENT, foreground="white", bordercolor=AKZENT, lightcolor=AKZENT,
                 darkcolor=AKZENT, font=(SCHRIFT, 9, "bold"))
    st.map("Primaer.TButton", background=[("disabled", "#c9d3e3"), ("active", AKZENT_DUNKEL), ("pressed", AKZENT_DUNKEL)],
           foreground=[("disabled", "white"), ("active", "white")],
           bordercolor=[("disabled", "#c9d3e3"), ("active", AKZENT_DUNKEL), ("focus", AKZENT_DUNKEL)],
           lightcolor=[("disabled", "#c9d3e3"), ("active", AKZENT_DUNKEL)],
           darkcolor=[("disabled", "#c9d3e3"), ("active", AKZENT_DUNKEL)])
    st.configure("Gefahr.TButton", foreground=ROT)
    st.map("Gefahr.TButton", foreground=[("disabled", HELLGRAU), ("active", ROT)], bordercolor=[("active", ROT)])
    # beschriftete Rahmen der übernommenen Reiterinhalte: EINE weiße Karte (Rand unsichtbar, sonst stand die
    # Überschrift über einer zweiten Umrandung), Überschrift innen links, dunkel und fett
    st.configure("Gruppe.TLabelframe", background=KARTE, bordercolor=KARTE, lightcolor=KARTE, darkcolor=KARTE,
                 relief="flat", borderwidth=0, padding=(px(14), px(1), px(14), px(8)),
                 labelmargins=(px(14), px(8), px(14), px(3)))         # enger: „ohne scrollen“ (Nutzer 27.11.2026)
    # Rahmentitel im dunkleren Akzent-Blau (Nutzer 27.11.2026), Seitentitel und Name im tiefen Blau (TITEL_BLAU)
    st.configure("Gruppe.TLabelframe.Label", background=KARTE, foreground=AKZENT_DUNKEL, font=(SCHRIFT, 10, "bold"))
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


def rollbalken_bei_bedarf(balken):
    """yscrollcommand für Listen/Textfelder: der Rollbalken erscheint nur, wenn der Inhalt nicht ganz hineinpasst
    (Nutzer 27.11.2026: Rollbalken bei einer einzigen Zeile). Der Balken muss mit grid gesetzt sein."""
    def setzen(erst, letzt):
        balken.set(erst, letzt)
        try:
            if float(erst) <= 0.0 and float(letzt) >= 1.0:
                balken.grid_remove()
            else:
                balken.grid()
        except tk.TclError:
            pass
    return setzen


def ordner_symbol(groesse=None):
    """Kleines Ordnersymbol in Logo-Blau für Ordnerbäume (Nutzer 27.11.2026: „Die Ordner sind auch sehr blass“)."""
    groesse = groesse or px(16)
    schluessel = f"ordner_{groesse}"
    if schluessel in BILDER or Image is None:
        return BILDER.get(schluessel)
    s = groesse * 4
    luft = int(s * 0.45)                       # rechts etwas Abstand zum Namen (Symbol klebte sonst am Text)
    b = Image.new("RGBA", (s + luft, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([s * 0.06, s * 0.18, s * 0.46, s * 0.36], radius=s // 14, fill=(32, 75, 135, 255))  # Lasche
    d.rounded_rectangle([s * 0.06, s * 0.28, s * 0.94, s * 0.84], radius=s // 10, fill=AKZENT_RGB + (255,))
    d.rounded_rectangle([s * 0.06, s * 0.40, s * 0.94, s * 0.84], radius=s // 10, fill=(84, 133, 201, 255))
    BILDER[schluessel] = ImageTk.PhotoImage(b.resize(((s + luft) // 4, groesse), Image.LANCZOS))
    return BILDER[schluessel]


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
    return tk.Frame(eltern, bg=KARTE, highlightthickness=1, highlightbackground=RAND, padx=px(10), pady=px(8))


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
             "erfolg": (GRUEN, "white", "#116432"), "stopp": (ROT, "white", "#a51f1f")}

    def __init__(self, eltern, text, befehl=None, art="sekundaer", gross=False, hinweis=None, grund=None):
        self.art = art
        bg, fg, hover = self.STILE[art]
        if art == "leise" and grund:
            bg = grund
        mit_rand = art in ("sekundaer", "gefahr")
        super().__init__(eltern, text=text, bg=bg, fg=fg, cursor="hand2",
                         font=(SCHRIFT, 11 if gross else 9, "bold" if art in ("primaer", "erfolg", "stopp") or gross
                               else "normal"),
                         padx=18 if gross else 12, pady=8 if gross else 5, takefocus=1,
                         highlightthickness=1 if mit_rand else 0,
                         highlightbackground=KNOPF_RAND if art != "gefahr" else "#e6a1a1",
                         highlightcolor=AKZENT)
        self.normal, self.hover, self.schrift, self.befehl, self.aktiv = bg, hover, fg, befehl, True
        self.rand = self.cget("highlightbackground")
        self._hover_rand = {"sekundaer": AKZENT, "gefahr": ROT}.get(art, self.rand)
        self._hover_fg = {"sekundaer": AKZENT_DUNKEL}.get(art, fg)
        self.bind("<Enter>", self._rein)
        self.bind("<Leave>", self._raus)
        self.bind("<Button-1>", lambda e: self.invoke())
        self.bind("<Return>", lambda e: self.invoke())
        self.bind("<space>", lambda e: self.invoke())
        self.bind("<FocusIn>", lambda e: self.configure(highlightthickness=2, highlightbackground=AKZENT))
        self.bind("<FocusOut>", lambda e: self.configure(highlightthickness=1 if mit_rand else 0,
                                                         highlightbackground=self.rand))
        if hinweis:
            gui_dialoge.Hinweis(self, hinweis)

    def _rein(self, _e=None):
        if self.aktiv:
            self.configure(bg=self.hover, highlightbackground=self._hover_rand, fg=self._hover_fg)

    def _raus(self, _e=None):
        self.configure(bg=self.normal, highlightbackground=self.rand, fg=self.schrift if self.aktiv else HELLGRAU)

    def invoke(self):
        if self.aktiv and self.befehl:
            return self.befehl()

    def sperren(self, gesperrt):
        """Ausgrauen und wieder freigeben."""
        self.aktiv = not gesperrt
        self.configure(fg=HELLGRAU if gesperrt else self.schrift, cursor="arrow" if gesperrt else "hand2",
                       takefocus=0 if gesperrt else 1, bg=self.normal)

    def farbe(self, art):
        """Art wechseln (z. B. Start blau -> Stoppen rot), ohne den Knopf neu zu bauen."""
        self.art = art
        self.normal, self.schrift, self.hover = self.STILE[art]
        self._hover_fg = self.schrift
        self._hover_rand = self.rand
        self.configure(bg=self.normal, fg=self.schrift if self.aktiv else HELLGRAU)


def frage(eltern, text, grund=KARTE):
    """Kleines „?“ mit Hinweis beim Darüberfahren (statt langer Erklärtexte)."""
    l = tk.Label(eltern, text="?", font=(SCHRIFT, 8, "bold"), fg=AKZENT, bg=AKZENT_HELL, width=2,
                 cursor="question_arrow")
    gui_dialoge.Hinweis(l, text)
    return l


def karte(eltern, titel=None, hilfe=None, untertitel=None):
    """Weiße Karte mit dünnem Rand und fetter Überschrift. Inhalt in .innen."""
    rahmen = tk.Frame(eltern, bg=KARTE, highlightthickness=1, highlightbackground=RAND)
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
            w = w.master
        if w is not None and w.rollbar() and w.cv.winfo_ismapped():
            w.cv.yview_scroll(-1 if e.delta > 0 else 1, "units")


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
               for schl, symbol, gruppe in (("taggen", "🏷", "workflow"), ("gesichter", "☺", "workflow"),
                                            ("haustiere", "🐾", "workflow"),        # Schritt 188
                                            ("tageditor", "✎", "workflow"), ("sicherungen", "⟲", "werkzeuge"),
                                            ("bereinigen", "🗂", "werkzeuge"), ("system", "⚙", "system")))
GRUPPEN = {g: _stil_text("gruppen", g) for g in ("workflow", "werkzeuge", "system")}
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
KPI = tuple((s, _stil_text("kpi", s), farbe) for s, farbe in (("gesamt", TEXT), ("offen", AKZENT), ("getaggt", GRUEN),
                                                    ("rest", TEXT), ("je", TEXT)))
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
                         "UNSCHAERFE_HINWEIS", "UNSCHAERFE_GRENZE", "GPS_ZU_ORT_AUFLOESEN", "GEO_MAX_FEHLER",
                         "ORTSNAMEN_VORSILBEN_ENTFERNEN")}
# Bisherige Reiternamen -> Seite und Unterreiter der neuen Oberfläche (Fenster-Merker, Hinweise, Tests).
# Schritt 212: interne Namen (gespeichert im Fenster-Merker), werden NICHT übersetzt und nicht angezeigt.
REITER_ORT = {"Fotos taggen": ("taggen", "durchlauf"), "KI-Einstellungen": ("taggen", "ki"),
              "Schlagwörter": ("taggen", "tags"), "Metadaten schreiben": ("taggen", "meta"),
              "Gesichter": ("gesichter", None), "Haustiere": ("haustiere", None), "Tag-Editor": ("tageditor", None),
              "Sicherungen": ("sicherungen", None), "Ordner bereinigen": ("bereinigen", None),
              "Technik & System": ("system", None)}
