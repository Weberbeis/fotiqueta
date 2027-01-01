@echo off
rem Baut dist\Fotiqueta.exe aus Fotiqueta.py, Fotiqueta_kern.py, den Modulen ft_*.py,
rem dateinamen_bereinigen.py (Reiter "Ordner bereinigen"), foto_backups.py (Reiter "Sicherungen") und uebergabe.py
rem (Schritt 502: Uebergabe an Fotiqueta Albums, gleiche Datei wie dort) - alle im
rem selben Ordner wie diese Datei. Dazu kommen ExifTool und die Gesichtserkennungs-Modelle (Ordner "modelle").
rem Voraussetzung: Python 3.10 oder neuer von python.org (mit tkinter, "Add python.exe to PATH" angehakt).
setlocal
cd /d "%~dp0"
title Fotiqueta V27.01.01 - EXE erstellen

if not exist "Fotiqueta.py" (echo FEHLER: Fotiqueta.py fehlt in %CD% & goto ende)
if not exist "Fotiqueta_kern.py" (echo FEHLER: Fotiqueta_kern.py fehlt in %CD% & goto ende)
if not exist "dateinamen_bereinigen.py" (echo FEHLER: dateinamen_bereinigen.py fehlt in %CD% & goto ende)
if not exist "foto_backups.py" (echo FEHLER: foto_backups.py fehlt in %CD% & goto ende)
if not exist "uebergabe.py" (echo FEHLER: uebergabe.py fehlt in %CD% & goto ende)
for %%m in (einstellungen exiftool sicherung protokoll bibliotheken tags ort ki bildpruefung zahlen problemfotos rechtschreibung gesichter verknuepfung ordnerangaben tageditor tiere sprache nacharbeiten ausgabe inhalt beispielfotos uebersicht alben verzeichnis pruefung) do if not exist "ft_%%m.py" (echo FEHLER: ft_%%m.py fehlt in %CD% & goto ende)
for %%m in (einstellungen system dialoge texte stil problemfotos nacharbeiten gesichter alben tageditor seite_einstellungen seite_gesichter seite_sicherungen seite_bereinigen tiere seite_taggen seite_system lauf datenpflege uebersicht seite_alben seite_verzeichnis seite_pruefen haupt) do if not exist "gui_%%m.py" (echo FEHLER: gui_%%m.py fehlt in %CD% & goto ende)
rem Schritt 205/210: Texte und Erkennungsmuster in sprachen\<kuerzel>\<modul>.json - kommen in die EXE (--add-data)
for %%s in (de en es) do if not exist "sprachen\%%s\allgemein.json" (echo FEHLER: sprachen\%%s\allgemein.json fehlt in %CD% & goto ende)
rem Schritt 236: Sprache der Tags (Bibliotheksnamen je Sprache) in inhalt\<kuerzel>\*.json - ebenfalls per --add-data
for %%s in (de en es) do if not exist "inhalt\%%s\bibliotheken.json" (echo FEHLER: inhalt\%%s\bibliotheken.json fehlt in %CD% & goto ende)
if not exist "requirements-build.txt" (echo FEHLER: requirements-build.txt fehlt in %CD% & goto ende)
rem Programmsymbol (Schritt 74): wird in die EXE eingebettet (Explorer/Taskleiste) und fuer die Fenster mitgegeben.
set "SYMBOL="
if exist "Fotiqueta.ico" set SYMBOL=--icon "%CD%\Fotiqueta.ico" --add-data "%CD%\Fotiqueta.ico;."
if not exist "Fotiqueta.ico" echo HINWEIS: Fotiqueta.ico fehlt - die EXE bekommt das Standardsymbol.

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (echo FEHLER: Python nicht gefunden. Bitte von python.org installieren. & goto ende)

%PY% -c "import tkinter" 2>nul
if errorlevel 1 (echo FEHLER: tkinter fehlt. Bitte Python von python.org verwenden, nicht aus dem Microsoft Store. & goto ende)

echo [1/3] Pakete in den erprobten Versionen installieren (requirements-build.txt) ...
rem Feste Versionen statt --upgrade: Der Bau bleibt reproduzierbar, eine neue Paketversion kann ihn nicht
rem unbemerkt brechen. Aktualisieren: Versionen in requirements-build.txt aendern, Tests laufen lassen, bauen.
%PY% -m pip install -r requirements-build.txt
if errorlevel 1 (echo FEHLER bei pip install. & goto ende)

echo [2/3] EXE bauen (dauert etwa 3-5 Minuten, das Fenster zeigt dabei lange nichts Neues) ...
echo     Die alte Fotiqueta.exe wird jetzt geloescht, die neue erscheint erst ganz am Ende in dist.
rem Zwischendateien AUSSERHALB von OneDrive ablegen: OneDrive sperrt sonst beim Synchronisieren Dateien im
rem Ordner "build" ("Zugriff verweigert"). Nur die fertige EXE landet hier in "dist".
set "ARBEIT=%LOCALAPPDATA%\Fotiqueta_build"
if exist "dist\Fotiqueta.exe" del /q "dist\Fotiqueta.exe" 2>nul
if exist "dist\Fotiqueta.exe" (echo FEHLER: dist\Fotiqueta.exe ist noch geoeffnet - bitte Fotiqueta schliessen. & goto ende)
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name Fotiqueta --collect-submodules openai --collect-all onnxruntime %SYMBOL% --add-data "%CD%\sprachen;sprachen" --add-data "%CD%\inhalt;inhalt" --workpath "%ARBEIT%" --distpath "%CD%\dist" "%CD%\Fotiqueta.py"
if errorlevel 1 (echo FEHLER beim Bauen. & goto ende)
if exist "build" rd /s /q "build" 2>nul

echo [3/3] ExifTool dazulegen ...
rem Reihenfolge: 1) Ordner "exiftool" hier im Paket  2) exiftool.exe + exiftool_files hier im Paket
rem              3) installiertes ExifTool (PATH, z. B. per "winget install OliverBetz.ExifTool")
rem Aktualisieren: "winget upgrade OliverBetz.ExifTool" ausfuehren und die EXE neu bauen.
rem Schritt 106: Ordner nicht mehr loeschen und sofort neu anlegen (rd + mkdir/xcopy), sondern per robocopy /MIR
rem abgleichen - unter OneDrive entstanden sonst Konfliktordner "(# Name clash ... #)" und ein leerer Ordner modelle.
set "ETDIR="
set "ETQUELLE="
if exist "exiftool\exiftool.exe" if exist "exiftool\exiftool_files\" (set "ETDIR=%CD%\exiftool\" & set "ETQUELLE=Paketordner (exiftool\)")
if not defined ETDIR if exist "exiftool.exe" if exist "exiftool_files\" (set "ETDIR=%CD%\" & set "ETQUELLE=Paketordner")
if not defined ETDIR for /f "delims=" %%i in ('where exiftool 2^>nul') do if not defined ETDIR if exist "%%~dpiexiftool_files\" (set "ETDIR=%%~dpi" & set "ETQUELLE=installiertes ExifTool")
if not defined ETDIR if exist "%LOCALAPPDATA%\Programs\ExifTool\exiftool_files\" (set "ETDIR=%LOCALAPPDATA%\Programs\ExifTool\" & set "ETQUELLE=installiertes ExifTool")
if not defined ETDIR goto kein_exiftool

rem robocopy: Rueckgabewert 0-7 = in Ordnung, ab 8 = Fehler. /R:2 /W:1 = bei gesperrten Dateien nur kurz warten.
robocopy "%ETDIR%exiftool_files" "dist\exiftool\exiftool_files" /MIR /R:2 /W:1 /NJH /NJS /NFL /NDL /NP >nul
if errorlevel 8 (echo FEHLER beim Kopieren von exiftool_files. & goto ende)
copy /y "%ETDIR%exiftool.exe" "dist\exiftool\exiftool.exe" >nul
if errorlevel 1 (echo FEHLER beim Kopieren von exiftool.exe. & goto ende)
set "ETVER="
for /f "delims=" %%v in ('dist\exiftool\exiftool.exe -ver 2^>nul') do set "ETVER=%%v"
if not defined ETVER (echo FEHLER: Kopiertes ExifTool startet nicht. & goto ende)
echo     ExifTool %ETVER% aus %ETQUELLE% nach dist\exiftool kopiert.
echo     Quelle: %ETDIR%
goto exiftool_fertig

:kein_exiftool
if exist "dist\exiftool" rd /s /q "dist\exiftool"
echo     Kein ExifTool gefunden - die EXE nutzt dann ExifTool aus dem PATH
echo     oder den Ordner, der in der Oberflaeche angegeben wird.
echo     Tipp: "winget install OliverBetz.ExifTool" ausfuehren und neu bauen.

:exiftool_fertig
rem Gesichtserkennung (Schritt 71) und Tiererkennung (Schritt 186): die Modelle samt Lizenztexten liegen im Ordner
rem "modelle" neben der EXE. Schritt 199: jede Erkennung einzeln pruefen - vorher kannte die Pruefung nur die
rem Gesichter-Modelle (fehlende Tier-Modelle blieben unbemerkt, ein fehlendes Gesichter-Modell loeschte alle).
echo     Modelle fuer Gesichter- und Tiererkennung dazulegen ...
if not exist "modelle\*.onnx" goto keine_modelle
robocopy "modelle" "dist\modelle" /MIR /R:2 /W:1 /NJH /NJS /NFL /NDL /NP >nul
if errorlevel 8 (echo FEHLER beim Kopieren der Modelle nach dist\modelle. & goto ende)
set "GES_OK=1"
if not exist "dist\modelle\face_recognition_sface_2021dec.onnx" set "GES_OK="
if not exist "dist\modelle\face_detection_yunet_2023mar.onnx" set "GES_OK="
set "TIER_OK=1"
if not exist "dist\modelle\object_detection_nanodet_2022nov.onnx" set "TIER_OK="
if not exist "dist\modelle\dinov2_small_int8.onnx" set "TIER_OK="
if defined GES_OK (echo     Gesichtserkennung: Modelle kopiert.) else (echo HINWEIS: Gesichter-Modelle fehlen - die Gesichtserkennung ist in der EXE nicht verfuegbar.)
if defined TIER_OK (echo     Tiererkennung: Modelle kopiert.) else (echo HINWEIS: Tier-Modelle fehlen - die Tiererkennung ist in der EXE nicht verfuegbar.)
goto modelle_fertig
:keine_modelle
if exist "dist\modelle" rd /s /q "dist\modelle"
echo     Ordner "modelle" fehlt - Gesichter- und Tiererkennung sind in der EXE dann nicht verfuegbar.
:modelle_fertig
rem OneDrive-Konfliktordner aus frueheren Baeufen melden (z. B. "exiftool (# Name clash ... #)").
for /d %%k in ("dist\*Name clash*" "dist\*Edit conflict*") do echo HINWEIS: OneDrive-Konfliktordner gefunden, bitte loeschen: %%k
echo.
echo Fertig: %CD%\dist\Fotiqueta.exe
echo Die Datei Fotiqueta.spec kann geloescht werden (Zwischendateien liegen in %ARBEIT%).
echo.
rem Kein Explorer-Fenster und kein "pause" mehr nach dem Erfolg: Die neue EXE startet direkt von hier aus,
rem das Fenster schliesst sich danach selbst (vorher musste es erst mit einer Taste beendet werden).
echo ERFOLG: Die neue EXE ist fertig. Ohne Tastendruck schliesst sich dieses Fenster nach 60 Sekunden.
choice /c SON /t 60 /d N /m "S = Fotiqueta jetzt starten, O = Ordner dist oeffnen, N = beenden (nach 60 s automatisch)"
if errorlevel 3 goto fertig
if errorlevel 2 (start "" explorer "%CD%\dist" & goto fertig)
start "" "%CD%\dist\Fotiqueta.exe"
:fertig
endlocal
exit /b 0

:ende
rem Externe Pruefung 15.12.2026: Fehlercode 1 zurueckgeben - vorher meldete die Datei auch nach einem Fehler 0
rem (ein aufrufendes Skript hielt den Bau dann fuer gelungen)
echo.
pause
endlocal
exit /b 1
