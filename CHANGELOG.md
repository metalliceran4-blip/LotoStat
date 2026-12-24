# Journal des versions

Numerotation : `MAJEUR.MINEUR.CORRECTIF` (ex. 1.2.3). GitHub Actions attribue le numero automatiquement
a chaque push sur `main` : correctif +1 par defaut, `[minor]` ou `[major]` dans le message de commit pour monter le mineur ou le majeur.
Le fichier `VERSION` sert de plancher : la release prend le plus grand numero entre le calcul automatique et `VERSION`.
Le detail de chaque release est genere automatiquement dans l'onglet Releases.

## 1.4.3 - correctif "git push a echoue" + erreurs.txt a la racine
- `erreurs.txt` est maintenant ecrit a la racine du projet (a cote des .bat) et contient aussi les 60 dernieres lignes du journal.
- Les messages de git (stderr) sont desormais enregistres dans le journal : la cause exacte d'un echec d'envoi apparait dans `erreurs.txt`.
- `INSTALLER_TOUT.bat` : verifie/renouvelle l'autorisation GitHub `workflow` (necessaire pour envoyer `.github/workflows`) ; si le depot distant a deja un autre historique, fusion automatique, puis remplacement en dernier recours.
- `PUBLIER.bat` : si le workflow quotidien des tirages a ajoute un commit, recupere-le (`pull --rebase`) puis renvoie.

## 1.4.2 - fichier texte des erreurs
- Chaque script (`build_local.bat`, `INSTALLER_TOUT.bat`, `PUBLIER.bat`, `RECUPERER_LOG.bat`) cree `logs\erreurs.txt` : versions des outils (Windows, Python, Git, GitHub CLI) + toutes les lignes d'erreur avec leur contexte.
- Logiciel Windows : bouton "Ouvrir le journal des erreurs" dans Mon espace.

## 1.4.1 - correctifs de compilation + journaux
- Android : controle lint non bloquant pour `assembleRelease`.
- Windows : le journal du logiciel n'exige plus Python 3.9+ (compatible 3.8).
- `build_local.bat` : tests + EXE + installateur avec journal `logs\build_*.log` et message d'erreur precis.
- `RECUPERER_LOG.bat` : telecharge le journal de la derniere construction GitHub Actions (`logs\ci_*.log`) ; fait aussi automatiquement par `INSTALLER_TOUT.bat` et `PUBLIER.bat` en cas d'echec.

## 1.4.0 - logique consensus + verification historique
- Nouvelle logique de grille (Windows et Android) : consensus de 3 indicateurs a poids egaux (frequence totale, frequence recente, retard), puis meilleure grille parmi les 15 meilleurs numeros respectant le profil typique (2-3 impairs, 2-3 numeros <= 24, somme dans la plage 10%-90% de l'historique).
- La logique se recalcule a chaque nouveau tirage (indicateurs et bornes du profil).
- Affichage du profil de la grille et de la part des tirages historiques ayant ce profil.
- Windows : nouvel ecran "Verification historique" (onglet Analyse) comparant la logique au hasard.

## 1.3.1 - classement automatique des tirages par categorie
- Un tirage recu de la FDJ est range selon sa date : un tirage special tombant un jour hors lundi/mercredi/samedi (ex. vendredi 25 decembre 2026) est classe Grand Loto de Noel, donc dans "Grands Lotos".
- Un Loto classique qui tombe un 25 decembre (lundi, mercredi ou samedi) reste un Loto.
- Donnees embarquees reclassees : les 8 tirages du 24/25 decembre des archives Grand Loto passent en Grand Loto de Noel.
- Vendredi 13 hors archive Super Loto -> Super Loto ; autre tirage special -> Grand Loto.

## 1.3.0 - icone + regroupement des grands tirages
- Nouvelle icone (boules de loto) : application Windows (.exe, installateur, fenetre) et application Android.
- Super Loto, Grand Loto et Grand Loto de Noel sont regroupes en un seul choix "Grands Lotos" (statistiques, tirage, resultats, historique) ; le Loto reste separe.
- Une grille generee pour "Grands Lotos" est remplacee par le tirage officiel de l'un des trois jeux a la meme date.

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
