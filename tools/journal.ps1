# Fonctions communes : erreurs.txt a la racine, push Git robuste, autorisation GitHub "workflow"

function Write-ErrorSummary([string]$logPath) {
  try {
    $root = Split-Path $PSScriptRoot -Parent
    $out = Join-Path $root "erreurs.txt"
    $lines = @(Get-Content $logPath -ErrorAction SilentlyContinue)
    $py = if (Get-Command python -ErrorAction SilentlyContinue) { (python --version 2>&1 | Out-String).Trim() } else { "absent" }
    $git = if (Get-Command git -ErrorAction SilentlyContinue) { (git --version 2>&1 | Out-String).Trim() } else { "absent" }
    $gh = if (Get-Command gh -ErrorAction SilentlyContinue) { (gh --version 2>&1 | Select-Object -First 1 | Out-String).Trim() } else { "absent" }
    $hdr = @("LotoStats - resume des erreurs",
             "Date            : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')",
             "Journal complet : $logPath",
             "Windows         : $([Environment]::OSVersion.VersionString)",
             "PowerShell      : $($PSVersionTable.PSVersion)",
             "Python          : $py",
             "Git             : $git",
             "GitHub CLI      : $gh",
             "")
    $pat = '(?i)error|erreur|failed|echec|exception|fatal|traceback|cannot|introuvable|denied|refus|rejected|scope'
    $hits = New-Object System.Collections.Generic.List[string]
    for ($i = 0; $i -lt $lines.Count; $i++) {
      if ($lines[$i] -match $pat) {
        $s = [Math]::Max(0, $i - 2); $e = [Math]::Min($lines.Count - 1, $i + 2)
        $hits.Add("--- ligne $($i + 1) ---")
        for ($j = $s; $j -le $e; $j++) { $hits.Add($lines[$j]) }
      }
    }
    if ($hits.Count -eq 0) { $hits.Add("Aucune erreur detectee dans le journal.") }
    $tail = @("", "=== Fin du journal (60 dernieres lignes) ===")
    if ($lines.Count -gt 0) { $tail += $lines[([Math]::Max(0, $lines.Count - 60))..($lines.Count - 1)] }
    ($hdr + $hits.ToArray() + $tail) | Out-File $out -Encoding utf8
    Write-Host "Fichier texte des erreurs : $out" -ForegroundColor Yellow
  } catch { Write-Host "Resume des erreurs impossible : $($_.Exception.Message)" }
}

# Execute une commande en capturant TOUT (y compris stderr) dans le journal ; retourne le code de sortie
function Invoke-Logged([scriptblock]$sb) {
  $o = & $sb 2>&1 | ForEach-Object { "$_" }
  $code = $LASTEXITCODE
  foreach ($l in $o) { Write-Host $l }
  return $code
}

# Le jeton GitHub doit avoir l'autorisation "workflow" pour envoyer .github/workflows
function Ensure-WorkflowScope {
  $st = (gh auth status 2>&1 | Out-String)
  if ($st -notmatch "workflow") {
    Write-Host ">> Autorisation 'workflow' manquante : renouvellement (validation dans le navigateur)" -ForegroundColor Yellow
    gh auth refresh -h github.com -s workflow
    if ($LASTEXITCODE -ne 0) { throw "Impossible d'ajouter l'autorisation workflow a GitHub CLI" }
    gh auth setup-git
  }
}

# Premier envoi : gere depot distant deja existant avec un autre historique
function Push-Initial {
  $c = Invoke-Logged { git push -u origin main }
  if ($c -eq 0) { return }
  Write-Host ">> Envoi refuse : fusion avec le depot GitHub existant ..." -ForegroundColor Yellow
  $c = Invoke-Logged { git fetch origin main }
  if ($c -eq 0) {
    $c = Invoke-Logged { git merge origin/main --allow-unrelated-histories -X ours -m "Fusion avec le depot existant" }
    if ($c -eq 0) {
      $c = Invoke-Logged { git push -u origin main }
      if ($c -eq 0) { return }
    } else { Invoke-Logged { git merge --abort } | Out-Null }
  }
  Write-Host ">> Derniere solution : remplacement de l'historique distant (le depot ne sert qu'a ce logiciel)." -ForegroundColor Yellow
  $c = Invoke-Logged { git push -u origin main --force }
  if ($c -ne 0) { throw "git push a echoue meme apres fusion et remplacement (voir erreurs.txt)" }
}

# Envois suivants : le workflow quotidien de donnees peut avoir ajoute un commit sur GitHub
function Push-Normal {
  $c = Invoke-Logged { git push }
  if ($c -eq 0) { return }
  Write-Host ">> Envoi refuse : recuperation des commits distants puis nouvel essai ..." -ForegroundColor Yellow
  $c = Invoke-Logged { git pull --rebase --autostash origin main }
  if ($c -ne 0) { throw "git pull --rebase a echoue (voir erreurs.txt)" }
  $c = Invoke-Logged { git push }
  if ($c -ne 0) { throw "git push a echoue (voir erreurs.txt)" }
}
