# LotoStats

Logiciel Windows d'analyse statistique du Loto (Loto, Super Loto, Grand Loto). Le Loto est un jeu de hasard :
aucune analyse ne predit les tirages et l'esperance de gain est negative.

## Mise en ligne automatique (de A a Z)

Double-clique sur **`INSTALLER_TOUT.bat`**. Le script :

1. installe Git et GitHub CLI si besoin (winget) ;
2. te connecte a GitHub (une seule validation dans le navigateur) ;
3. cree le depot public **LotoStat** et prepare le code ;
4. cree la cle de signature Android (installe Java si besoin), l'enregistre comme secret GitHub et en garde une sauvegarde dans `Documents\LotoStats-cle-android` ;
5. envoie le code : GitHub Actions construit Windows (`.exe` + installateur) et Android (`.apk`) puis publie une Release ;
6. telecharge l'installateur Windows et le lance (`C:\Program Files\LotoStats`).

Pour chaque changement ulterieur : **`PUBLIER.bat`**.

## Versions identiques Windows / Android

Une seule numerotation `MAJEUR.MINEUR.CORRECTIF` calculee par le workflow ; elle est injectee dans l'appli Windows (`version.py`)
et dans l'APK (`versionName`). Le `versionCode` Android vaut `MAJEUR*10000 + MINEUR*100 + CORRECTIF`.

## Android

- Scanne `QRCode_Android.png` (racine du projet) : il ouvre la derniere Release, ou tu telecharges l'APK.
- Telecharge `LotoStats-X.Y.Z.apk` depuis l'onglet Releases (sur le telephone) et installe-le (autoriser les sources inconnues).
- Au demarrage, l'appli interroge GitHub : si une version plus recente existe, elle demande « Mettre a jour / Plus tard ».
- Les tirages de l'APK sont ceux integres a chaque release (le workflow quotidien publie une nouvelle version quand de nouveaux tirages sont disponibles).
- Journal : `Android/data/fr.lotostats.app/files/lotostats.log`.
- **Garde la cle** `Documents\LotoStats-cle-android` : une mise a jour Android n'est acceptee que si elle est signee avec la meme cle.

## Tirages FDJ automatiques

Le workflow `data-update.yml` s'execute chaque jour : s'il trouve de nouveaux tirages, il met a jour
`data/donnees_loto.json`, commit, et declenche une nouvelle version. Les logiciels installes la recoivent via leur mise a jour.

## Journaux

- **`erreurs.txt`** (a la racine du projet) : fichier texte a m'envoyer en cas de probleme (resume des erreurs, recree a chaque script).

- Erreur de compilation locale : `build_local.bat` ecrit `logs\build_*.log`. Erreur sur GitHub : `RECUPERER_LOG.bat` ecrit `logs\ci_*.log`.

- Scripts : dossier `logs\` (un fichier par execution). En cas d'erreur, le chemin du journal est affiche.
- Logiciel : `%APPDATA%\LotoStats\lotostats.log`.

## Jeux

- **Loto** : tirages 5 numeros + Chance.
- **Grands Lotos** : Super Loto, Grand Loto et Grand Loto de Noel regroupes (memes regles 5 + Chance). Aucun tirage du Grand Loto de Noel n'est present dans les donnees pour l'instant ; l'echantillon regroupe reste petit (73 tirages), donc peu fiable.
- Icone : `assets/icon.png` (source), `assets/lotostats.ico` (Windows), mipmaps Android.

## Logique de la grille

1. Trois indicateurs par numero : frequence sur tout l'historique, frequence recente (poids 0,995 par tirage), retard (tirages depuis la derniere sortie), chacun normalise (z-score) puis moyenne a poids egaux.
2. Parmi les 15 meilleurs numeros, on retient la combinaison de 5 au meilleur score respectant le profil typique : 2-3 impairs, 2-3 numeros <= 24, somme entre le 10e et le 90e percentile des sommes historiques.
3. Numero Chance : meme consensus sur les 10 valeurs.
4. L'historique utilise est strictement anterieur a la date choisie ; tout est recalcule a chaque nouveau tirage.

Aucune de ces logiques ne predit un tirage : l'ecran "Verification historique" le montre.

## Classement automatique des tirages

A chaque mise a jour (et import manuel), chaque tirage est range par sa date (`logic.classer`) :

- Grand Loto de Noel : tirage special des 24/25 decembre ;
- Super Loto : vendredi 13 hors des jours Loto ; Grand Loto : autres tirages speciaux ;
- Loto : tirages classiques du lundi, mercredi et samedi, meme un 25 decembre.

## Mises a jour

- Chaque `git push` sur `main` publie une nouvelle version (1.0.0, 1.0.1, 1.0.2...).
  Ajoute `[minor]` ou `[major]` au message de commit pour changer le numero mineur / majeur.
- Le logiciel interroge l'API GitHub Releases au demarrage (desactivable dans *Mon espace*), propose la nouvelle version,
  telecharge l'installateur, verifie sa somme SHA-256, puis l'installe et se relance.
- Les tirages officiels se mettent a jour separement (archives FDJ).

## Donnees

Les donnees de l'utilisateur sont dans `%APPDATA%\LotoStats` (et non dans Program Files, non inscriptible).
La desinstallation les conserve.

## Developpement

```
python -m unittest discover -s tests -v
python src/main.py
build_local.bat      # build local (+ installateur si Inno Setup 6 est installe)
```

## Limites connues

- L'`.exe` n'est pas signe : Windows SmartScreen peut afficher un avertissement au premier lancement.
- Le depot doit etre public pour les mises a jour automatiques sans identifiants.
- La lecture automatique des archives FDJ depend de la page FDJ ; l'import manuel ZIP reste disponible.
