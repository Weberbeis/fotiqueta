# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 375: externe Prüfung (13.12.2026, Stand Schritt 374) - bestätigte Befunde: Lauf-Übersicht traut keinem
# fremden Pfad (K1), Ordner-Angaben nachtragen lässt vorhandene Tags ganz (K2), ExifTool ohne Verknüpfungen (H1),
# Laufwerkswurzel (H2), keine Ordnersuche je Tastendruck (H3), Einstellungen vor „In die Fotos schreiben“ (H4),
# alte Berichte nur im eigenen Ordner (H5), Unteralben nicht immer „neu“ (M1), Umbenennen erst prüfen (M2),
# Ordner-Angaben beim Beenden (M3), Präfix beim Umbenennen (M4), reservierte Ordnernamen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, importlib.util, tempfile, shutil

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_tags, ft_uebersicht, ft_protokoll, ft_alben, ft_ordnerangaben
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def quelltext(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


tmp = tempfile.mkdtemp(prefix="fotiqueta_v79_")
try:
    # ---------- K1: Lauf-Übersicht - nur Fotos im Ordner des Berichts
    print("K1: Lauf-Übersicht")
    os.makedirs(os.path.join(tmp, "Urlaub"))
    fremd = {"Status": "Aktualisiert", "Ordner": "Urlaub", "Dateiname": "a.jpg",
             "Vollstaendiger_Pfad": os.path.join(os.sep, "Windows", "System32", "cmd.exe")}
    f = ft_uebersicht.foto_eintrag(fremd, tmp)
    check("fremder „Vollstaendiger_Pfad“ wird nicht übernommen", f["pfad"] == os.path.join(tmp, "Urlaub", "a.jpg"),
          f["pfad"])
    unc = ft_uebersicht.foto_eintrag({"Status": "Aktualisiert", "Ordner": "..", "Dateiname": "x.jpg",
                                      "Vollstaendiger_Pfad": r"\\server\freigabe\x.jpg"}, tmp)
    check("„..“ im Ordner → kein Pfad, kein Link", unc["pfad"] == "" and ft_uebersicht._link(unc, tmp) == "",
          (unc["pfad"], ft_uebersicht._link(unc, tmp)))
    exe = ft_uebersicht.foto_eintrag({"Status": "Aktualisiert", "Ordner": ".", "Dateiname": "start.exe"}, tmp)
    check("keine Bild-Endung → kein Pfad", exe["pfad"] == "", exe["pfad"])
    check("Vorschau eines leeren Pfads bleibt leer", ft_uebersicht.vorschau_daten(exe["pfad"]) == "")
    check("gültiges Foto: Link relativ", ft_uebersicht._link(f, tmp) == "Urlaub/a.jpg", ft_uebersicht._link(f, tmp))

    # ---------- K2: Ordner-Angaben nachtragen ohne Änderung an vorhandenen Tags
    print("K2: Ordner-Angaben nachtragen")
    ALT = {k: getattr(E, k) for k in ("ALLE_TAGS_ERSETZEN", "UNERWUENSCHTE_AUS_VORHANDENEN", "SYNONYME_AUF_VORHANDENE")}
    kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
    meta = {"Subject": ["Karpfen", "Urlaub"], "Keywords": ["Karpfen", "Urlaub"]}
    try:
        E.ALLE_TAGS_ERSETZEN = True
        voll = ft_tags.plane_tags(meta, [], kontext, "a.jpg", feste=["Familie"])
        nur = ft_tags.plane_tags(meta, [], kontext, "a.jpg", feste=["Familie"], nur_ordner_angaben=True)
        check("Gegenprobe: mit „Alle ersetzen“ fielen eigene Tags weg", "Karpfen" not in voll["subject"], voll["subject"])
        check("nur Ordner-Angaben: eigene Tags bleiben, festes Tag kommt dazu",
              {"Karpfen", "Urlaub", "Familie"} <= set(nur["subject"]) and not nur["entfernt"], nur)
    finally:
        for k, v in ALT.items():
            setattr(E, k, v)
    kq = quelltext("Fotiqueta_kern.py")
    check("Kern: plane_tags mit nur_ordner_angaben", "nur_ordner_angaben=bool(oa_nachtragen)" in kq)
    check("Kern: kein Fotiqueta-Marker beim Nachtragen", "marker_vorhanden=(et_status == \"Ja\") or bool(oa_nachtragen)" in kq)
    check("Kern: nur noch vorhandene frühere KI-Tags", "if str(t).strip().lower() in im_foto]" in kq)

    # ---------- H1: ExifTool folgt keinen Verknüpfungen
    check("H1: -i SYMLINKS beim rekursiven Lesen", '"-r", "-i", "SYMLINKS"' in quelltext("ft_exiftool.py"))

    # ---------- H2: Laufwerkswurzel
    print("H2: Laufwerkswurzel")
    wurzel = os.sep if os.name != "nt" else "f:\\"
    datei = os.path.join(wurzel, "fotos", "a.jpg")
    check("Datei unter der Wurzel erkannt", ft_ordnerangaben.ordner_angaben_liegt_unter(datei, wurzel))
    check("Ordner selbst", ft_ordnerangaben.ordner_angaben_liegt_unter(wurzel, wurzel))
    a_ = os.path.join(wurzel, "foto")
    check("„fotos“ liegt nicht in „foto“", not ft_ordnerangaben.ordner_angaben_liegt_unter(datei, a_))
    check("Kern nutzt die Prüfung", "ft_ordnerangaben.ordner_angaben_liegt_unter(pn, on)" in kq)

    # ---------- H3/H4/M2/M3: Oberfläche (Quelltext - ohne Fenster prüfbar)
    se = quelltext("gui_seite_einstellungen.py")
    check("H3: kein Trace mehr, der bei jedem Tastendruck den Ordner durchsucht",
          'trace_add("write", lambda *a: self.ordner_angaben_info_zeigen())' not in se)
    check("H3: Zahl kommt aus der Prüfung im Hintergrund",
          "self.ordner_angaben_info_zeigen(anzahl=angaben)" in quelltext("gui_haupt.py"))
    check("H4: Einstellungen vor „In die Fotos schreiben“ übernommen, Fenster tritt zurück",
          'pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)' in se and "d.withdraw()" in se)
    ga = quelltext("gui_alben.py")
    check("M2: Umbenennen prüft Lauf und Einstellungen vor dem Speichern",
          ga.index("e.app.lauf.laeuft()") < ga.index("ordner_angaben_album_umbenennen(wurzel, alt, neu, speichern=True)"))
    check("M3: Beenden fragt nach ungespeicherten Ordner-Angaben",
          "not self.ordner_angaben_schliessen()" in quelltext("gui_haupt.py"))

    # ---------- H5: alte Berichte nur für Fotos im eigenen Ordner
    print("H5: alte Berichte")
    unter = os.path.join(tmp, "Geteilt")
    check("voller Pfad im Ordner des Berichts gilt",
          ft_protokoll._csv_foto_pfad({"Vollstaendiger_Pfad": os.path.join(unter, "a.jpg")}, unter)
          == os.path.join(unter, "a.jpg"))
    nachbar = ft_protokoll._csv_foto_pfad({"Vollstaendiger_Pfad": os.path.join(tmp, "Nachbar", "b.jpg"),
                                           "Ordner": ".", "Dateiname": "b.jpg"}, unter)
    check("voller Pfad im Nachbarordner → nur relativ zum Bericht",
          nachbar is not None and os.path.normcase(nachbar) == os.path.normcase(os.path.join(unter, "b.jpg")), nachbar)
    check("„..“ im Ordner → unbrauchbar",
          ft_protokoll._csv_foto_pfad({"Ordner": "..", "Dateiname": "c.jpg"}, unter) is None)
    check("ohne Dateiname → unbrauchbar", ft_protokoll._csv_foto_pfad({"Vollstaendiger_Pfad": "x"}, unter) is None)

    # ---------- M1/M4/Ordnernamen: Alben
    print("Alben")
    meta_a = {"TagsList": ["Album/Venezuela/Venezuela 2019"], "Subject": ["Venezuela", "Venezuela 2019"]}
    plan = {"subject": ["Venezuela", "Venezuela 2019"], "tagslist": ["Album/Venezuela/Venezuela 2019"],
            "hierarchicalsubject": None}
    check("M1: vorhandenes Unteralbum gilt nicht als neu",
          ft_alben.plan_ergaenzen(plan, meta_a, ["Venezuela/Venezuela 2019"]) == [])
    check("M4: „Artikel“ wird nicht zu „Kunstikel“",
          "Kunstikel" not in ft_alben.album_umbenannt("Art/Artikel", "Art", "Kunst"),
          ft_alben.album_umbenannt("Art/Artikel", "Art", "Kunst"))
    check("M4: sprechender Name zieht weiter mit",
          ft_alben.album_umbenannt("Venezuela/Venezuela 2019", "Venezuela", "Südamerika") == "Südamerika/Südamerika 2019")
    check("reservierter Gerätename als Ordner entschärft",
          ft_alben._sicherer_ordnername("CON") != "CON" and ft_alben._sicherer_ordnername("nul.txt").startswith("_")
          and ft_alben._sicherer_ordnername("Console") == "Console")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
