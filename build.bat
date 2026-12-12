@echo off
REM Baut SongSelect2ChordPro.exe mit dem Virtual Environment (.venv) neben dieser Datei.
REM Ergebnis: dist\SongSelect2ChordPro.exe
setlocal
cd /d "%~dp0"

set "VENV=%~dp0.venv"
set "PY=%VENV%\Scripts\python.exe"

if not exist "%PY%" (
    echo .venv nicht gefunden, wird angelegt ...
    python -m venv "%VENV%"
    if errorlevel 1 goto :fail
)

if not exist icon.ico (
    echo icon.ico fehlt neben build.bat
    goto :fail
)

REM pip in der .venv sicherstellen und immer ueber DIESES Python aufrufen
"%PY%" -m ensurepip --upgrade >nul 2>&1
"%PY%" -m pip install --upgrade pip
if errorlevel 1 goto :fail
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto :fail

"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name SongSelect2ChordPro ^
  --icon icon.ico ^
  --add-data "icon.ico;." ^
  --collect-all customtkinter ^
  songselect_gui.py
if errorlevel 1 goto :fail

echo.
echo Fertig: %~dp0dist\SongSelect2ChordPro.exe
pause
exit /b 0

:fail
echo.
echo FEHLER: siehe Meldungen oben.
pause
exit /b 1
