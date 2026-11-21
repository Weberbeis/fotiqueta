@echo off
rem Baut dist\Foto_tagger.exe aus Foto_tagger_GUI.py, Foto_tagger_kern.py, dateinamen_bereinigen.py (Reiter
rem "Dateinamen") und foto_backups.py (Reiter "Sicherungen verwalten") - alle im selben Ordner wie diese Datei.
rem Voraussetzung: Python 3.10 oder neuer von python.org (mit tkinter, "Add python.exe to PATH" angehakt).
setlocal
cd /d "%~dp0"
title Foto_tagger V26.11.22 - EXE erstellen

if not exist "Foto_tagger_GUI.py" (echo FEHLER: Foto_tagger_GUI.py fehlt in %CD% & goto ende)
if not exist "Foto_tagger_kern.py" (echo FEHLER: Foto_tagger_kern.py fehlt in %CD% & goto ende)
if not exist "dateinamen_bereinigen.py" (echo FEHLER: dateinamen_bereinigen.py fehlt in %CD% & goto ende)
if not exist "foto_backups.py" (echo FEHLER: foto_backups.py fehlt in %CD% & goto ende)
if not exist "requirements-build.txt" (echo FEHLER: requirements-build.txt fehlt in %CD% & goto ende)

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

echo [2/3] EXE bauen (dauert 1-3 Minuten) ...
rem Zwischendateien AUSSERHALB von OneDrive ablegen: OneDrive sperrt sonst beim Synchronisieren Dateien im
rem Ordner "build" ("Zugriff verweigert"). Nur die fertige EXE landet hier in "dist".
set "ARBEIT=%LOCALAPPDATA%\Foto_tagger_build"
if exist "dist\Foto_tagger.exe" del /q "dist\Foto_tagger.exe" 2>nul
if exist "dist\Foto_tagger.exe" (echo FEHLER: dist\Foto_tagger.exe ist noch geoeffnet - bitte Foto_tagger schliessen. & goto ende)
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name Foto_tagger --collect-submodules openai --workpath "%ARBEIT%" --distpath "%CD%\dist" "%CD%\Foto_tagger_GUI.py"
if errorlevel 1 (echo FEHLER beim Bauen. & goto ende)
if exist "build" rd /s /q "build" 2>nul

echo [3/3] ExifTool dazulegen ...
rem Reihenfolge: 1) Ordner "exiftool" hier im Paket  2) exiftool.exe + exiftool_files hier im Paket
rem              3) installiertes ExifTool (PATH, z. B. per "winget install OliverBetz.ExifTool")
rem Aktualisieren: "winget upgrade OliverBetz.ExifTool" ausfuehren und die EXE neu bauen.
if exist "dist\exiftool" rd /s /q "dist\exiftool"
set "ETDIR="
set "ETQUELLE="
if exist "exiftool\exiftool.exe" if exist "exiftool\exiftool_files\" (set "ETDIR=%CD%\exiftool\" & set "ETQUELLE=Paketordner (exiftool\)")
if not defined ETDIR if exist "exiftool.exe" if exist "exiftool_files\" (set "ETDIR=%CD%\" & set "ETQUELLE=Paketordner")
if not defined ETDIR for /f "delims=" %%i in ('where exiftool 2^>nul') do if not defined ETDIR if exist "%%~dpiexiftool_files\" (set "ETDIR=%%~dpi" & set "ETQUELLE=installiertes ExifTool")
if not defined ETDIR if exist "%LOCALAPPDATA%\Programs\ExifTool\exiftool_files\" (set "ETDIR=%LOCALAPPDATA%\Programs\ExifTool\" & set "ETQUELLE=installiertes ExifTool")
if not defined ETDIR goto kein_exiftool

mkdir "dist\exiftool"
copy /y "%ETDIR%exiftool.exe" "dist\exiftool\exiftool.exe" >nul
if errorlevel 1 (echo FEHLER beim Kopieren von exiftool.exe. & goto ende)
xcopy /e /i /y /q "%ETDIR%exiftool_files" "dist\exiftool\exiftool_files" >nul
if errorlevel 1 (echo FEHLER beim Kopieren von exiftool_files. & goto ende)
set "ETVER="
for /f "delims=" %%v in ('dist\exiftool\exiftool.exe -ver 2^>nul') do set "ETVER=%%v"
if not defined ETVER (echo FEHLER: Kopiertes ExifTool startet nicht. & goto ende)
echo     ExifTool %ETVER% aus %ETQUELLE% nach dist\exiftool kopiert.
echo     Quelle: %ETDIR%
goto exiftool_fertig

:kein_exiftool
echo     Kein ExifTool gefunden - die EXE nutzt dann ExifTool aus dem PATH
echo     oder den Ordner, der in der Oberflaeche angegeben wird.
echo     Tipp: "winget install OliverBetz.ExifTool" ausfuehren und neu bauen.

:exiftool_fertig
echo.
echo Fertig: %CD%\dist\Foto_tagger.exe
echo Die Datei Foto_tagger.spec kann geloescht werden (Zwischendateien liegen in %ARBEIT%).
echo.
rem Kein Explorer-Fenster und kein "pause" mehr nach dem Erfolg: Die neue EXE startet direkt von hier aus,
rem das Fenster schliesst sich danach selbst (vorher musste es erst mit einer Taste beendet werden).
choice /c SON /t 60 /d N /m "S = Foto_tagger jetzt starten, O = Ordner dist oeffnen, N = beenden (nach 60 s automatisch)"
if errorlevel 3 goto fertig
if errorlevel 2 (start "" explorer "%CD%\dist" & goto fertig)
start "" "%CD%\dist\Foto_tagger.exe"
:fertig
endlocal
exit /b 0

:ende
echo.
pause
