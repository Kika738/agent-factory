# Contribuer au marketplace de plugins

1. Créez une branche de travail.
2. Créez `plugins/<nom-du-plugin>/` avec `plugin.json`, `agenthub.json` et `README.md`.
3. Ajoutez au moins un profil sous `com.github.copilot/agents/` ou un skill sous `skills/<nom>/SKILL.md`. Conservez les ressources et références locales dans le dossier du plugin.
4. Déclarez chaque profil dans `agenthub.json` avec une typologie : `Développement`, `Tests/QA`, `Architecture`, `Data` ou `Sécurité`. Pour un plugin skill-only, indiquez `agents: []` et une typologie `agent_type` au niveau du plugin.
5. Utilisez `status: draft` pour un brouillon ; définissez `visibility` à `public` ou `private` selon les règles de l’entreprise.
6. Dans cette version, seuls les profils Copilot et les skills sont acceptés : n’ajoutez pas de hooks, scripts autonomes ni configurations MCP. N’ajoutez jamais `.github/workflows/`, de secrets, de fichiers `.env` ou de données clients.
7. Exécutez `python scripts/validate_catalog.py`, `python scripts/generate_catalog.py` et `python -m unittest discover -s tests -v`. Incluez la mise à jour générée de `.github/plugin/marketplace.json`.
8. Ouvrez une pull request. Après revue et fusion, les plugins publiés sont ajoutés au marketplace GitHub Copilot CLI et à la vitrine.

Le manifeste `plugin.json` suit le schéma Agent Plugins 1.0.0. Les champs Agent Hub sont gardés dans `agenthub.json` afin de ne pas étendre le schéma officiel. Voir le [README](README.md#créer-et-installer-un-plugin-copilot-cli) pour les exemples complets.

## Versions et mises à jour

La version s’applique au plugin complet et suit `MAJEUR.MINEUR.CORRECTIF`. Mettez-la à jour dans `plugin.json` et documentez les changements dans `CHANGELOG.md`. Le dépôt Git conserve l’historique ; le marketplace publie la version courante.

## Revue et validation

Les scripts et workflows ne sont pas exécutés par le portail. Les liens Markdown relatifs doivent rester à l’intérieur du dossier du plugin. Les fichiers de prévisualisation sont limités à 200 Ko. L’approbation et la fusion de la pull request sont le contrôle qui rend le plugin disponible.
