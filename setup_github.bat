@echo off
setlocal
title LotoStats - Publication automatique sur GitHub
echo === Etape 1/4 : verification des outils ===
where git >nul 2>nul || (echo Git est absent. Installe-le : winget install --id Git.Git -e & pause & exit /b 1)
where gh  >nul 2>nul || (echo GitHub CLI est absent. Installe-le : winget install --id GitHub.cli -e & pause & exit /b 1)
echo === Etape 2/4 : connexion a GitHub ===
gh auth status >nul 2>nul || gh auth login
if errorlevel 1 (echo Connexion echouee. & pause & exit /b 1)
echo === Etape 3/4 : creation du depot ===
set /p REPO=Nom du depot GitHub [loto-stats] : 
if "%REPO%"=="" set REPO=loto-stats
if not exist .git (
  git init -b main
  git add .
  git commit -m "Version initiale"
)
gh repo create %REPO% --public --source . --remote origin --push
if errorlevel 1 (echo Depot deja existant ? On pousse simplement. & git push -u origin main)
echo === Etape 4/4 : termine ===
echo GitHub Actions construit maintenant l'installateur (3 a 5 minutes).
echo Suis l'avancement : gh run watch
echo La release (installateur + somme de controle) apparaitra dans l'onglet Releases.
echo Le depot doit rester PUBLIC pour que les mises a jour se telechargent sans identifiants.
pause
