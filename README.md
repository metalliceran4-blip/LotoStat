# LotoStats

Logiciel Windows d'analyse statistique du Loto (Loto, Super Loto, Grand Loto). Le Loto est un jeu de hasard :
aucune analyse ne predit les tirages et l'esperance de gain est negative.

## Mise en ligne automatique (de A a Z)

Double-clique sur **`INSTALLER_TOUT.bat`**. Le script :

1. installe Git et GitHub CLI si besoin (winget) ;
2. te connecte a GitHub (une seule validation dans le navigateur) ;
3. cree le depot public et envoie le code ;
4. suit la construction GitHub Actions (tests, version, `.exe`, installateur, Release) ;
5. telecharge l'installateur et le lance : installation dans `C:\Program Files\LotoStats`.

Pour chaque changement ulterieur : **`PUBLIER.bat`** (commit, push, suivi de la construction, numero de version affiche).

## Tirages FDJ automatiques

Le workflow `data-update.yml` s'execute chaque jour : s'il trouve de nouveaux tirages, il met a jour
`data/donnees_loto.json`, commit, et declenche une nouvelle version. Les logiciels installes la recoivent via leur mise a jour.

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
