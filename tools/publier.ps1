# Publication d'une nouvelle version - journal : logs\publier_AAAAMMJJ_HHMMSS.log
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force logs | Out-Null
. (Join-Path $PSScriptRoot "journal.ps1")
$log = Join-Path "logs" ("publier_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
Start-Transcript -Path $log -Force | Out-Null
$ErrorActionPreference = "Continue"
function Check([string]$what) { if ($LASTEXITCODE -ne 0) { throw "$what a echoue (code $LASTEXITCODE)" } }
try {
  $msg = Read-Host "Description du changement"
  if ([string]::IsNullOrWhiteSpace($msg)) { $msg = "Mise a jour" }
  $t = Read-Host "Type : [Entree]=correctif  m=mineur  M=majeur"
  if ($t -ceq "m") { $msg += " [minor]" } elseif ($t -ceq "M") { $msg += " [major]" }
  git add -A
  if (git status --porcelain) { git commit -m $msg; Check "git commit" } else { Write-Host "Aucun changement a publier."; return }
  Push-Normal
  Start-Sleep -Seconds 12
  $id = (gh run list --workflow release.yml --limit 1 --json databaseId --jq ".[0].databaseId" | Out-String).Trim()
  if (-not $id) { throw "Aucune construction trouvee : verifie l'onglet Actions." }
  gh run watch $id --exit-status
  if ($LASTEXITCODE -ne 0) {
    $ci = Join-Path "logs" ("ci_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
    gh run view $id 2>&1 | Out-File $ci -Encoding utf8
    gh run view $id --log-failed 2>&1 | Out-File $ci -Append -Encoding utf8
    Write-Host "Journal de l'echec : $((Resolve-Path $ci).Path)" -ForegroundColor Yellow
  }
  Check "Construction GitHub Actions (journal ci_*.log dans logs)"
  gh release view --json tagName,url --jq '"Nouvelle version : " + .tagName + "  " + .url'
}
catch {
  Write-Host "ERREUR : $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Journal complet : $((Resolve-Path $log).Path)  (envoie-moi ce fichier)" -ForegroundColor Yellow
}
finally { Stop-Transcript | Out-Null; Write-ErrorSummary $log }
