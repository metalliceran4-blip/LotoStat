# Build local - journal : logs\build_AAAAMMJJ_HHMMSS.log
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force logs | Out-Null
. (Join-Path $PSScriptRoot "journal.ps1")
$log = Join-Path "logs" ("build_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
Start-Transcript -Path $log -Force | Out-Null
$ErrorActionPreference = "Continue"
function Check([string]$what) { if ($LASTEXITCODE -ne 0) { throw "$what a echoue (code $LASTEXITCODE)" } }
try {
  $v = (Get-Content VERSION -Raw).Trim()
  Write-Host "Version : $v   |   Python :"; python --version; Check "Python introuvable (installe Python 3.12 et coche Add to PATH)"
  "__version__ = `"$v`"`nREPO = `"`"" | Set-Content -Path src\version.py -Encoding utf8
  Write-Host "=== Tests ==="
  python -m unittest discover -s tests -v; Check "Tests"
  Write-Host "=== PyInstaller ==="
  python -m pip install --upgrade pyinstaller; Check "Installation de PyInstaller"
  python -m PyInstaller --noconfirm --onefile --windowed --name LotoStats --icon assets/lotostats.ico --paths src --add-data "data/donnees_loto.json;." --add-data "assets/lotostats.ico;." src/main.py; Check "PyInstaller"
  Write-Host "EXE : dist\LotoStats.exe"
  $iscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
  if (Test-Path $iscc) {
    Write-Host "=== Inno Setup ==="
    & $iscc "/DAppVersion=$v" installer\LotoStats.iss; Check "Inno Setup"
    Write-Host "Installateur : installer\Output\LotoStats-Setup-$v.exe"
  } else { Write-Host "Inno Setup 6 absent : seul l'EXE a ete cree (winget install JRSoftware.InnoSetup)." }
  Write-Host "TERMINE."
}
catch {
  Write-Host ""
  Write-Host "ERREUR : $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Journal complet : $((Resolve-Path $log).Path)  (envoie-moi ce fichier)" -ForegroundColor Yellow
}
finally { Stop-Transcript | Out-Null; Write-ErrorSummary $log }
