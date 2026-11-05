# Ajouter une solution ou une application

1. Créer une branche de travail.
2. Créer votre dossier sous `solutions/` ou `applications/`, avec un README, les métadonnées YAML et le profil Copilot. Aucun agent d’exemple n’est fourni.
3. Mettre à jour l’identifiant (identique au nom du dossier), la version, le propriétaire, la description et le chemin du profil.
4. Choisir explicitement `visibility: public` ou `visibility: private`. Commencer en privé pour les contenus internes.
5. Adapter le README, le profil Copilot et les skills. Les sous-dossiers assets, references et scripts sont facultatifs.
6. Garder les liens Markdown locaux à l’intérieur du dossier de l’entrée. Les ressources partagées doivent être distribuées avec chaque entrée qui en dépend.
7. Lancer `python scripts/validate_catalog.py`, puis `python -m unittest discover -s tests -v` et `python scripts/build_site.py`.
8. Ouvrir une pull request. Après revue et fusion sur main, le workflow publie les entrées publiques.

## Versions

Une version s’applique au dossier complet. Utiliser `MAJEUR.MINEUR.CORRECTIF` et mettre à jour `CHANGELOG.md`. Le dépôt Git conserve l’historique ; le catalogue et les ZIP ne contiennent que la version courante de chaque entrée. La distribution de plusieurs anciennes versions est hors de ce MVP.

## Contenus et chemins

Les liens symboliques et les références vers des fichiers extérieurs au dossier sont rejetés. Ne pas ajouter de secrets, fichiers .env ni de données clients dans une entrée. Le packaging conserve tous les fichiers du dossier, y compris les assets binaires. Les prévisualisations texte sont limitées à 200 Ko par fichier.
