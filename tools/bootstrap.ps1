$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") }
function Need($cmd, $id) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
    Write-Host ">> Installation de $id ..."
    winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements
    Refresh-Path
  }
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "$cmd introuvable apres installation. Relance ce script." }
}
Write-Host "=== 1/5 Outils (Git, GitHub CLI) ==="
Need git Git.Git
Need gh GitHub.cli

Write-Host "=== 2/5 Connexion GitHub (une seule fois, dans le navigateur) ==="
gh auth status *> $null
if ($LASTEXITCODE -ne 0) { gh auth login --web --git-protocol https --scopes "repo,workflow" }
gh auth setup-git
$login = (gh api user --jq .login).Trim()
if (-not (git config user.name))  { git config --global user.name  $login }
if (-not (git config user.email)) { git config --global user.email "$login@users.noreply.github.com" }

Write-Host "=== 3/5 Depot GitHub ==="
$name = Read-Host "Nom du depot [loto-stats]"
if ([string]::IsNullOrWhiteSpace($name)) { $name = "loto-stats" }
if (-not (Test-Path .git)) { git init -b main; git add -A; git commit -m "Version initiale" }
gh repo view "$login/$name" *> $null
if ($LASTEXITCODE -ne 0) {
  gh repo create $name --public --source . --remote origin --push
} else {
  if (-not (git remote)) { git remote add origin "https://github.com/$login/$name.git" }
  git push -u origin main
}

Write-Host "=== 4/5 Construction automatique (GitHub Actions) ==="
Start-Sleep -Seconds 10
$id = (gh run list --workflow release.yml --limit 1 --json databaseId --jq ".[0].databaseId").Trim()
gh run watch $id --exit-status

Write-Host "=== 5/5 Installation ==="
$dir = Join-Path $env:TEMP "lotostats"; New-Item -ItemType Directory -Force $dir | Out-Null
gh release download --pattern "LotoStats-Setup-*.exe" --dir $dir --clobber
$exe = Get-ChildItem $dir -Filter "LotoStats-Setup-*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Write-Host "Installateur : $($exe.FullName)"
Start-Process $exe.FullName
Write-Host "Termine. Depot : https://github.com/$login/$name"
