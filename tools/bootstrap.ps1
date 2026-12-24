# Installation automatique complete - journal : logs\bootstrap_AAAAMMJJ_HHMMSS.log
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force logs | Out-Null
. (Join-Path $PSScriptRoot "journal.ps1")
$log = Join-Path "logs" ("bootstrap_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
Start-Transcript -Path $log -Force | Out-Null
$ErrorActionPreference = "Continue"   # les messages d'information de git/gh (stderr) ne doivent pas arreter le script

function Check([string]$what) { if ($LASTEXITCODE -ne 0) { throw "$what a echoue (code $LASTEXITCODE)" } }
function Ok([scriptblock]$sb) { & $sb *> $null; return ($LASTEXITCODE -eq 0) }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") }
function Find-Keytool {
  $c = Get-Command keytool -ErrorAction SilentlyContinue
  if ($c) { return $c.Source }
  $p = Get-ChildItem "C:\Program Files\Microsoft\jdk-*\bin\keytool.exe","C:\Program Files\Eclipse Adoptium\jdk-*\bin\keytool.exe","C:\Program Files\Java\*\bin\keytool.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($p) { return $p.FullName }
  return $null
}
function Need($cmd, $id) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
    Write-Host ">> Installation de $id ..."
    winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements
    Refresh-Path
  }
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "$cmd introuvable apres installation. Ferme et relance ce script." }
}

try {
  Write-Host "=== 1/6 Outils (Git, GitHub CLI) ==="
  Need git Git.Git
  Need gh GitHub.cli

  Write-Host "=== 2/6 Connexion GitHub (une seule fois, dans le navigateur) ==="
  if (-not (Ok { gh auth status })) { gh auth login --web --git-protocol https --scopes "repo,workflow"; Check "Connexion GitHub" }
  gh auth setup-git
  Ensure-WorkflowScope
  $login = (gh api user --jq .login).Trim(); Check "Lecture du compte GitHub"
  if (-not (git config user.name))  { git config --global user.name  $login }
  if (-not (git config user.email)) { git config --global user.email "$login@users.noreply.github.com" }
  Write-Host "Compte : $login"

  $name = "LotoStat"
  Write-Host "=== 3/6 Depot GitHub : $login/$name ==="
  Remove-Item setup_github.bat -ErrorAction SilentlyContinue
  if (-not (Test-Path .git)) { git init -b main; Check "git init" }
  git add -A
  if (git status --porcelain) { git commit -m "Version initiale"; Check "git commit" }
  if (-not (Ok { gh repo view "$login/$name" })) {
    Write-Host "Creation du depot $login/$name ..."
    gh repo create $name --public --source . --remote origin; Check "Creation du depot"
  } else {
    Write-Host "Le depot existe deja."
    if (-not (git remote)) { git remote add origin "https://github.com/$login/$name.git" }
  }

  Write-Host "=== 4/6 Cle de signature Android (une seule fois) ==="
  $secrets = (gh secret list --repo "$login/$name" | Out-String)
  if ($secrets -notmatch "ANDROID_KEYSTORE_B64") {
    $keytool = Find-Keytool
    if (-not $keytool) {
      Write-Host ">> Installation de Java (pour creer la cle) ..."
      winget install --id Microsoft.OpenJDK.17 -e --silent --accept-package-agreements --accept-source-agreements
      Refresh-Path
      $keytool = Find-Keytool
    }
    if (-not $keytool) { throw "keytool introuvable : Java n'est pas installe correctement." }
    $pw = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 24 | ForEach-Object { [char]$_ })
    $jks = Join-Path $env:TEMP "lotostats-release.jks"
    Remove-Item $jks -ErrorAction SilentlyContinue
    & $keytool -genkeypair -keystore $jks -alias lotostats -keyalg RSA -keysize 2048 -validity 10000 -storepass $pw -keypass $pw -dname "CN=LotoStats, O=LotoStats, C=FR"
    Check "Creation de la cle Android"
    $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($jks))
    gh secret set ANDROID_KEYSTORE_B64 --repo "$login/$name" --body $b64; Check "Secret ANDROID_KEYSTORE_B64"
    gh secret set ANDROID_KEYSTORE_PASSWORD --repo "$login/$name" --body $pw; Check "Secret ANDROID_KEYSTORE_PASSWORD"
    $bk = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "LotoStats-cle-android"
    New-Item -ItemType Directory -Force $bk | Out-Null
    Copy-Item $jks (Join-Path $bk "lotostats-release.jks") -Force
    "alias=lotostats`r`nmot de passe=$pw" | Set-Content (Join-Path $bk "mot-de-passe.txt")
    Write-Host "Cle creee. SAUVEGARDE dans : $bk  (garde-la : sans elle, impossible de mettre a jour l'APK)"
  } else { Write-Host "Cle Android deja enregistree." }

  Write-Host "=== 5/6 Construction automatique (Windows + Android) ==="
  Push-Initial
  Start-Sleep -Seconds 12
  $id = (gh run list --workflow release.yml --limit 1 --json databaseId --jq ".[0].databaseId" | Out-String).Trim()
  if (-not $id) { throw "Aucune construction trouvee : verifie l'onglet Actions du depot." }
  gh run watch $id --exit-status
  if ($LASTEXITCODE -ne 0) {
    $ci = Join-Path "logs" ("ci_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
    gh run view $id 2>&1 | Out-File $ci -Encoding utf8
    gh run view $id --log-failed 2>&1 | Out-File $ci -Append -Encoding utf8
    Write-Host "Journal de l'echec : $((Resolve-Path $ci).Path)" -ForegroundColor Yellow
  }
  Check "Construction GitHub Actions (journal ci_*.log dans logs)"

  Write-Host "=== 6/6 Installation Windows ==="
  $dir = Join-Path $env:TEMP "lotostats"; New-Item -ItemType Directory -Force $dir | Out-Null
  gh release download --pattern "LotoStats-Setup-*.exe" --dir $dir --clobber; Check "Telechargement de l'installateur"
  $exe = Get-ChildItem $dir -Filter "LotoStats-Setup-*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  Write-Host "Installateur : $($exe.FullName)"
  Start-Process $exe.FullName
  $url = (gh release view --json url --jq .url | Out-String).Trim()
  Write-Host ""
  Write-Host "TERMINE."
  Write-Host "  Depot   : https://github.com/$login/$name"
  Write-Host "  Release : $url"
  Write-Host "  APK Android : ouvre le lien Release sur ton telephone et telecharge LotoStats-X.Y.Z.apk"
}
catch {
  Write-Host ""
  Write-Host "ERREUR : $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Journal complet : $((Resolve-Path $log).Path)  (envoie-moi ce fichier)" -ForegroundColor Yellow
}
finally { Stop-Transcript | Out-Null; Write-ErrorSummary $log }
