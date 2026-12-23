# Journal des versions

Numerotation : `MAJEUR.MINEUR.CORRECTIF` (ex. 1.2.3). GitHub Actions attribue le numero automatiquement
a chaque push sur `main` : correctif +1 par defaut, `[minor]` ou `[major]` dans le message de commit pour monter le mineur ou le majeur.
Le detail de chaque release est genere automatiquement dans l'onglet Releases.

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
