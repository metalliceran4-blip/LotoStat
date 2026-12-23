# Journal des versions

Numerotation : `MAJEUR.MINEUR.CORRECTIF` (ex. 1.2.3). GitHub Actions attribue le numero automatiquement
a chaque push sur `main` : correctif +1 par defaut, `[minor]` ou `[major]` dans le message de commit pour monter le mineur ou le majeur.
Le detail de chaque release est genere automatiquement dans l'onglet Releases.

## 1.2.0 - application Android (APK)
- Nouvelle application Android (Kotlin) : tirage statistique par date (calendrier Android), facteur de chance, memes donnees et meme algorithme que Windows.
- Verification des mises a jour au demarrage : message "Mettre a jour / Plus tard", telechargement, controle SHA-256, installation.
- Numero de version unique : Windows et Android portent exactement le meme numero a chaque release.
- Depot GitHub fixe a `LotoStat` (plus de question), creation automatique de la cle de signature Android.

## 1.1.1 - correctif scripts + journaux
- Correctif : `INSTALLER_TOUT.bat` s'arretait sur `gh repo view` (PowerShell traitait le message d'erreur de gh comme fatal).
- Journaux : `logs\bootstrap_*.log` et `logs\publier_*.log` pour les scripts, `%APPDATA%\LotoStats\lotostats.log` pour le logiciel.
- Le script reprend un depot Git local deja initialise et valide les fichiers modifies.

## 1.1.0 - automatisation complete
- `INSTALLER_TOUT.bat` : installe les outils, cree le depot GitHub, suit la construction, installe le logiciel.
- `PUBLIER.bat` : publie une nouvelle version en une commande.
- Workflow quotidien de mise a jour des tirages FDJ avec publication automatique.
- La premiere version publiee prend le numero du fichier `VERSION`.

## 1.0.0 - version initiale
- Tirage statistique unique par date, calendrier style Windows, facteur de chance.
- Interface type application FDJ, 4 themes.
- Historique : 7 816 tirages (Loto depuis 1976, Super Loto, Grand Loto), dont le Loto du 2 decembre 2026.
- Mise a jour des tirages depuis les archives FDJ (+ import manuel ZIP/CSV).
- Installateur Windows dans `C:\Program Files\LotoStats`, verification des mises a jour via GitHub Releases (controle SHA-256).
- Donnees utilisateur dans `%APPDATA%\LotoStats`.
