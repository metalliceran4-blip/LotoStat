$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$msg = Read-Host "Description du changement"
if ([string]::IsNullOrWhiteSpace($msg)) { $msg = "Mise a jour" }
$t = Read-Host "Type : [Entree]=correctif  m=mineur  M=majeur"
if ($t -ceq "m") { $msg += " [minor]" } elseif ($t -ceq "M") { $msg += " [major]" }
git add -A
git commit -m $msg
git push
Start-Sleep -Seconds 10
$id = (gh run list --workflow release.yml --limit 1 --json databaseId --jq ".[0].databaseId").Trim()
gh run watch $id --exit-status
Write-Host ""
gh release view --json tagName,url --jq '"Nouvelle version : " + .tagName + "  " + .url'
