@echo off
setlocal
set /p V=Version a construire [1.0.0] : 
if "%V%"=="" set V=1.0.0
> src\version.py echo __version__ = "%V%"
>> src\version.py echo REPO = ""
python -m pip install --upgrade pyinstaller
python -m PyInstaller --onefile --windowed --name LotoStats --icon assets/lotostats.ico --paths src --add-data "data/donnees_loto.json;." --add-data "assets/lotostats.ico;." src/main.py
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
  "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" /DAppVersion=%V% installer\LotoStats.iss
  echo Installateur : installer\Output\LotoStats-Setup-%V%.exe
) else (
  echo Inno Setup absent : seul dist\LotoStats.exe a ete cree. Installe Inno Setup 6 pour l'installateur.
)
pause
