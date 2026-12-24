# Recupere le journal de la derniere construction GitHub Actions -> logs\ci_AAAAMMJJ_HHMMSS.log
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force logs | Out-Null
. (Join-Path $PSScriptRoot "journal.ps1")
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$out = Join-Path "logs" "ci_$ts.log"
$ErrorActionPreference = "Continue"
$id = (gh run list --workflow release.yml --limit 1 --json databaseId --jq ".[0].databaseId" | Out-String).Trim()
if (-not $id) { Write-Host "Aucune construction trouvee (depot non cree ou aucun push)."; exit 1 }
"=== Resume ===" | Out-File $out -Encoding utf8
gh run view $id 2>&1 | Out-File $out -Append -Encoding utf8
"`n=== Etapes en echec ===" | Out-File $out -Append -Encoding utf8
gh run view $id --log-failed 2>&1 | Out-File $out -Append -Encoding utf8
Write-Host "Journal : $((Resolve-Path $out).Path)"
Write-ErrorSummary $out
